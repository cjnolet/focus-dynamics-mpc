"""Small owned packaging fixtures; no plugin loads, audio, or installations."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    'focus_finalize', Path(__file__).resolve().parents[1] / 'scripts/finalize_macos_vst3.py')
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


class ManifestTests(unittest.TestCase):
    def test_quoted_escaped_nested_and_comma_edges(self):
        rows = [
            ('{"a":[1,2,],"s":",}",}', {'a': [1, 2], 's': ',}'}),
            ('{"s":"quote\\\"comma,]","b":{"x":true,},}',
             {'s': 'quote"comma,]', 'b': {'x': True}}),
            ('[null,false,{"x":-1.25e+2},]', [None, False, {'x': -125.0}]),
            ('{"already":["strict",1]}', {'already': ['strict', 1]}),
            ('{"path":"a\\\\",}', {'path': 'a\\'}),
            ('{"key,}":"value,]",}', {'key,}': 'value,]'}),
            ('["\\u0022,]",]', ['",]']),
            ('{"empty":{},"array":[],}', {'empty': {}, 'array': []}),
            (' { "x" : [ 1 , \r\n\t ] , \n } ', {'x': [1]}),
            ('{"comma":",","brace":"}","bracket":"]",}',
             {'comma': ',', 'brace': '}', 'bracket': ']'}),
            ('["back\\\\\\\"quote,}",]', ['back\\"quote,}']),
            ('{"unicode":"FreqHeads café",}', {'unicode': 'FreqHeads café'}),
        ]
        for text, expected in rows:
            with self.subTest(text=text):
                normalized, removed, actual = pack.normalize_once(text)
                self.assertEqual(actual, expected)
                self.assertEqual(pack.strict_parse(normalized), expected)
                self.assertEqual(pack.normalize_once(normalized)[1], [])
                self.assertEqual(normalized, ''.join(c for i, c in enumerate(text)
                                                    if i not in removed))
                self.assertTrue(all(text[i] == ',' for i in removed))

    def test_malformed_rejected(self):
        rows = ['{"a":1,,}', '{"a":1,"a":2,}', '[NaN,]', '[Infinity,]',
                '{"a":1} trailing', '{"a":,}', '[1 2,]', '{"x":"unterminated}',
                '[,]', '{,}', '{"x":01,}', '{"x":1e,}', '[true,,false]',
                '{"x":"bad\\q",}']
        for text in rows:
            with self.subTest(text=text), self.assertRaises(ValueError):
                pack.normalize_once(text)


class BundleGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='focus-packaging-')
        self.addCleanup(self.temp.cleanup)
        # Resolve macOS /var or /tmp aliases before passing a requested output.
        self.root = Path(self.temp.name).resolve() / 'build'
        self.bundle = self.root / ('Release/VST3/' + pack.PRODUCT + '.vst3')
        self.info = self.bundle / 'Contents/Info.plist'
        self.manifest = self.bundle / 'Contents/Resources/moduleinfo.json'
        self.binary = self.bundle / ('Contents/MacOS/' + pack.PRODUCT)
        for path in (self.info, self.manifest, self.binary):
            path.parent.mkdir(parents=True, exist_ok=True)
        self.identity = dict(CFBundleIdentifier=pack.BUNDLE_ID,
                             CFBundleName=pack.PRODUCT, CFBundleDisplayName=pack.PRODUCT,
                             CFBundleExecutable=pack.PRODUCT, CFBundleVersion='0.5.5',
                             CFBundleShortVersionString='0.5.5', CFBundlePackageType='BNDL')
        self.semantic = {'Name': pack.PRODUCT, 'Version': '0.5.5',
                         'Factory Info': {'Vendor': pack.COMPANY},
                         'Classes': [{'CID': cid, 'Category': category,
                                      'Name': pack.PRODUCT, 'Vendor': pack.COMPANY,
                                      'Version': '0.5.5'}
                                     for cid, category in pack.CLASS_IDS.items()]}
        self.info.write_bytes(plistlib.dumps(self.identity))
        self.manifest.write_text(json.dumps(self.semantic)[:-1] + ',}', encoding='utf-8')
        self.binary.write_bytes(b'owned fixture only; not executable')

    def assert_refused(self, bundle=None, root=None, version='0.5.5'):
        before = self.manifest.read_bytes()
        with patch.object(pack.subprocess, 'run') as run:
            with self.assertRaises((ValueError, OSError)):
                pack.finalize(bundle or self.bundle, root or self.root, version)
            run.assert_not_called()
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_identity_mutations_refused_before_write_or_sign(self):
        for key in self.identity:
            changed = dict(self.identity, **{key: 'OTHER'})
            self.info.write_bytes(plistlib.dumps(changed))
            with self.subTest(plist_key=key):
                self.assert_refused()
        self.info.write_bytes(plistlib.dumps(self.identity))
        for location, key in [('root', 'Name'), ('root', 'Version'),
                              ('factory', 'Vendor'), ('class', 'CID'),
                              ('class', 'Category'), ('class', 'Name'),
                              ('class', 'Vendor'), ('class', 'Version')]:
            changed = copy.deepcopy(self.semantic)
            target = {'root': changed, 'factory': changed['Factory Info'],
                      'class': changed['Classes'][0]}[location]
            target[key] = 'OTHER'
            self.manifest.write_text(json.dumps(changed)[:-1] + ',}', encoding='utf-8')
            with self.subTest(location=location, key=key):
                self.assert_refused()

    def test_outside_output_and_version_refused(self):
        other = Path(self.temp.name).resolve() / 'other-build'
        other.mkdir()
        self.assert_refused(root=other)
        self.assert_refused(version='0.5.6')
        self.assert_refused(version='not-a-version')
        self.assert_refused(root=Path('/'))

    def test_symlink_bundle_and_member_refused(self):
        alias = self.bundle.parent / 'alias.vst3'
        alias.symlink_to(self.bundle, target_is_directory=True)
        self.assert_refused(bundle=alias)
        extra = self.bundle / 'Contents/linked'
        extra.symlink_to(self.binary)
        self.assert_refused()

    def test_hard_link_member_refused(self):
        os.link(self.binary, self.bundle / 'Contents/hard-linked')
        self.assert_refused()

    def test_wrong_bundle_basename_refused(self):
        renamed = self.bundle.with_name('Other.vst3')
        self.bundle.rename(renamed)
        with self.assertRaises(ValueError):
            pack.owned_paths(renamed, self.root)

    def test_missing_binary_refused(self):
        self.binary.unlink()
        self.assert_refused()

    def test_malformed_manifest_refused_before_write_or_sign(self):
        self.manifest.write_text('{"Name":NaN,}', encoding='utf-8')
        self.assert_refused()

    def test_sign_or_verification_failure_propagates(self):
        for fail_at in (0, 1):
            failure = pack.subprocess.CalledProcessError(1, ['codesign'])
            outcomes = [None, None]
            outcomes[fail_at] = failure
            with self.subTest(fail_at=fail_at):
                with patch.object(pack.subprocess, 'run', side_effect=outcomes) as run:
                    with self.assertRaises(pack.subprocess.CalledProcessError):
                        pack.finalize(self.bundle, self.root, '0.5.5')
                    self.assertEqual(run.call_count, fail_at + 1)

    def test_exact_sign_and_strict_verify_commands(self):
        with patch.object(pack.subprocess, 'run') as run:
            result = pack.finalize(self.bundle, self.root, '0.5.5')
        self.assertTrue(result['strict_json'])
        self.assertEqual(result['removed_commas'], 1)
        self.assertEqual(pack.strict_parse(self.manifest.read_text()), self.semantic)
        self.assertEqual(run.call_args_list[0].args[0],
                         ['/usr/bin/codesign', '--force', '--sign', '-',
                          '--timestamp=none', str(self.bundle)])
        self.assertEqual(run.call_args_list[1].args[0],
                         ['/usr/bin/codesign', '--verify', '--deep', '--strict',
                          '--verbose=4', str(self.bundle)])
        self.assertEqual(run.call_count, 2)
        self.assertTrue(all(call.kwargs == {'check': True} for call in run.call_args_list))


if __name__ == '__main__':
    unittest.main()
