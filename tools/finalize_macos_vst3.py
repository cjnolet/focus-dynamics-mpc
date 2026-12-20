#!/usr/bin/env python3
"""Finalize only an owned FOCUS macOS VST3 inside the requested build output.

Run after JUCE's factory-manifest step. No network, install, SDK or vendor edits.
The lexical normalizer/direct semantic reader originate in sealed H074.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess
import sys


def reject_constant(value):
    raise ValueError('non-JSON constant: ' + value)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key: ' + key)
        result[key] = value
    return result


def strict_parse(text):
    return json.loads(text, parse_constant=reject_constant,
                      object_pairs_hook=unique_object)


class OriginalSemanticReader:
    """Recursive grammar reader; admits only an optional final comma.

    This reads the original bytes directly rather than transforming them.
    Strings and numeric leaves use the strict standard-library decoder.
    """
    def __init__(self, text):
        self.text = text
        self.i = 0
        self.decoder = json.JSONDecoder(parse_constant=reject_constant,
                                        object_pairs_hook=unique_object)

    def whitespace(self):
        while self.i < len(self.text) and self.text[self.i] in ' \t\r\n':
            self.i += 1

    def value(self):
        self.whitespace()
        if self.i == len(self.text):
            raise ValueError('unexpected EOF')
        start = self.text[self.i]
        if start not in '[{':
            value, end = self.decoder.raw_decode(self.text, self.i)
            self.i = end
            return value
        closing = ']' if start == '[' else '}'
        is_object = start == '{'
        self.i += 1
        values = []
        self.whitespace()
        if self.i < len(self.text) and self.text[self.i] == closing:
            self.i += 1
            return {} if is_object else []
        while True:
            self.whitespace()
            if is_object:
                key, end = self.decoder.raw_decode(self.text, self.i)
                if not isinstance(key, str):
                    raise ValueError('object key must be a string')
                self.i = end
                self.whitespace()
                if self.i >= len(self.text) or self.text[self.i] != ':':
                    raise ValueError('expected colon')
                self.i += 1
                values.append((key, self.value()))
            else:
                values.append(self.value())
            self.whitespace()
            if self.i >= len(self.text):
                raise ValueError('unclosed container')
            token = self.text[self.i]
            self.i += 1
            if token == closing:
                break
            if token != ',':
                raise ValueError('expected comma or closing delimiter')
            self.whitespace()
            if self.i < len(self.text) and self.text[self.i] == closing:
                self.i += 1
                break
        return unique_object(values) if is_object else values

    def parse(self):
        value = self.value()
        self.whitespace()
        if self.i != len(self.text):
            raise ValueError('trailing material')
        return value


def normalize_once(text):
    removed = []
    quoted = False
    escaped = False
    output = []
    for i, char in enumerate(text):
        if quoted:
            output.append(char)
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == '"':
            quoted = True
        if char == ',':
            cursor = i + 1
            while cursor < len(text) and text[cursor] in ' \t\r\n':
                cursor += 1
            if cursor < len(text) and text[cursor] in '}]':
                removed.append(i)
                continue
        output.append(char)
    if quoted:
        raise ValueError('unclosed quoted string')
    normalized = ''.join(output)
    original_semantics = OriginalSemanticReader(text).parse()
    strict_semantics = strict_parse(normalized)
    if original_semantics != strict_semantics:
        raise ValueError('manifest semantic inequality')
    if len(normalized) != len(text) - len(removed):
        raise ValueError('unexpected edit count')
    return normalized, removed, strict_semantics


PRODUCT = 'FOCUS Dynamics'
BUNDLE_ID = 'audio.freqheads.focusdynamics'
COMPANY = 'FreqHeads'
CLASS_IDS = {
    'ABCDEF019182FAEB467265714664796E': 'Audio Module Class',
    'ABCDEF011234ABCD467265714664796E': 'Component Controller Class',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def owned_paths(bundle, build_output):
    """Reject escapes, linked files and unexpected bundle layouts before edits."""
    root = Path(build_output).resolve(strict=True)
    raw_bundle = Path(os.path.abspath(str(bundle)))
    require(root.is_dir() and root != Path(root.anchor), 'invalid build output')
    require(not raw_bundle.is_symlink(), 'symlink bundle refused')
    target = raw_bundle.resolve(strict=True)
    try:
        relative = target.relative_to(root)
    except ValueError:
        raise ValueError('bundle outside requested build output')
    require(len(relative.parts) >= 2 and target.name == PRODUCT + '.vst3'
            and target.parent.name == 'VST3', 'unexpected FOCUS bundle path')
    require(target.is_dir(), 'bundle must be a directory')
    # Refuse ancestor symlinks even when their resolved destination is internal.
    current = raw_bundle
    while current != current.parent:
        require(not current.is_symlink(), 'symlink bundle ancestor refused')
        if current == root:
            break
        current = current.parent
    for path in target.rglob('*'):
        require(not path.is_symlink(), 'symlink bundle member refused')
        mode = path.stat().st_mode
        require(stat.S_ISDIR(mode) or stat.S_ISREG(mode), 'special bundle member refused')
        if stat.S_ISREG(mode):
            require(path.stat().st_nlink == 1, 'hard-linked bundle member refused')
    info = target / 'Contents/Info.plist'
    manifest = target / 'Contents/Resources/moduleinfo.json'
    binary = target / ('Contents/MacOS/' + PRODUCT)
    require(all(path.is_file() for path in (info, manifest, binary)),
            'incomplete FOCUS bundle')
    return target, info, manifest, binary


def validate_identity(info, semantic, version):
    require(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version) is not None,
            'expected a three-component project version')
    expected = {
        'CFBundleIdentifier': BUNDLE_ID,
        'CFBundleName': PRODUCT,
        'CFBundleDisplayName': PRODUCT,
        'CFBundleExecutable': PRODUCT,
        'CFBundleVersion': version,
        'CFBundleShortVersionString': version,
        'CFBundlePackageType': 'BNDL',
    }
    require(all(info.get(key) == value for key, value in expected.items()),
            'non-FOCUS or mismatched bundle identity')
    require(isinstance(semantic, dict), 'manifest must be an object')
    require(semantic.get('Name') == PRODUCT and semantic.get('Version') == version,
            'non-FOCUS or mismatched manifest identity')
    require(isinstance(semantic.get('Factory Info'), dict)
            and semantic['Factory Info'].get('Vendor') == COMPANY,
            'non-FOCUS factory vendor')
    classes = semantic.get('Classes')
    require(isinstance(classes, list) and len(classes) == len(CLASS_IDS)
            and all(isinstance(row, dict) for row in classes),
            'unexpected FOCUS factory classes')
    require({row.get('CID') for row in classes} == set(CLASS_IDS),
            'unexpected FOCUS Freq/Fdyn class IDs')
    require(all(row.get('Name') == PRODUCT and row.get('Vendor') == COMPANY
                and row.get('Version') == version
                and row.get('Category') == CLASS_IDS[row['CID']] for row in classes),
            'non-FOCUS class identity')


def finalize(bundle, build_output, version):
    target, info_path, manifest, binary = owned_paths(bundle, build_output)
    raw = manifest.read_bytes()
    normalized, offsets, semantics = normalize_once(raw.decode('utf-8'))
    validate_identity(plistlib.loads(info_path.read_bytes()), semantics, version)
    # All containment, grammar and identity checks precede the sole manifest edit.
    if offsets:
        manifest.write_bytes(normalized.encode('utf-8'))
    require(strict_parse(manifest.read_text(encoding='utf-8')) == semantics,
            'written manifest semantic inequality')
    subprocess.run(['/usr/bin/codesign', '--force', '--sign', '-', '--timestamp=none',
                    str(target)], check=True)
    subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', '--verbose=4',
                    str(target)], check=True)
    require(manifest.read_bytes() == normalized.encode('utf-8'),
            'manifest changed during signing')
    return {'bundle': str(target), 'strict_json': True, 'semantics_preserved': True,
            'removed_commas': len(offsets), 'removed_comma_offsets': offsets,
            'original_manifest_sha256': hashlib.sha256(raw).hexdigest(),
            'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
            'adhoc_sign_and_deep_strict_verify': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--build-output', required=True)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(finalize(args.bundle, args.build_output, args.version), sort_keys=True))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print('FOCUS VST3 finalization failed: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

