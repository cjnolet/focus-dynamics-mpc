"""Verify Focus SDK integration without loading or changing an external SDK."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

p = Path(__file__).resolve().parents[1] / "scripts/build_mpc.py"
spec = importlib.util.spec_from_file_location("focus_mpc_recipe_test", p)
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)

class BuildRecipe(unittest.TestCase):
    def test_required_flags_and_sdk_source_preserved(self):
        with tempfile.TemporaryDirectory(prefix="focus recipe ") as d:
            root = Path(d); (root / "tools").mkdir()
            project = root / "project with spaces"; project.mkdir()
            marker = root / "invocation.txt"
            source = root / "tools/build.py"
            original = "COMMON_FLAGS=['-std=c++17', '-O2', '-ffp-contract=off', '-ffp-contract=fast']\ndef main(args):\n from pathlib import Path\n Path(" + repr(str(marker)) + ").write_text(repr((COMMON_FLAGS, args)))\n return 0\n"
            source.write_text(original)
            self.assertEqual(recipe.build(root, project, ["--target", "arm64"]), 0)
            import ast
            flags, args = ast.literal_eval(marker.read_text())
            self.assertEqual(flags[-3:], list(recipe.FP_FLAGS))
            self.assertEqual(args, [str(project.resolve()), "--target", "arm64"])
            self.assertEqual(source.read_text(), original)
            self.assertFalse((root / "tools/__pycache__").exists())

    def test_incompatible_or_fast_math_sdk_is_rejected(self):
        for text in ["COMMON_FLAGS='invalid'\ndef main(args): return 0\n", "COMMON_FLAGS=['-ffast-math']\ndef main(args): return 0\n", "COMMON_FLAGS=['-Ofast']\ndef main(args): return 0\n"]:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as d:
                root=Path(d);(root/'tools').mkdir();source=root/'tools/build.py';source.write_text(text)
                with self.assertRaises(ValueError): recipe.build(root, root/'project', [])
                self.assertEqual(source.read_text(),text)


    def test_profile_flags_metadata_and_environment_restoration(self):
        import ast
        import json
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory(prefix="focus profile recipe ") as d:
            root=Path(d);(root/'tools').mkdir();project=root/'project';project.mkdir()
            (project/'plugin.json').write_text(json.dumps({'manufacturer':'FreqHeads','name':'Focus DX'}))
            marker=root/'profile-call.txt'
            source=root/'tools/build.py'
            source.write_text("COMMON_FLAGS=['-std=c++17', '-O2']\ndef main(args):\n import os\n from pathlib import Path\n Path("+repr(str(marker))+").write_text(repr((COMMON_FLAGS, os.environ.get('MPC_PLUGIN_FOLDER'))))\n return 0\n")
            with patch.dict(os.environ, {'MPC_PLUGIN_FOLDER':'caller-owned-location'}):
                self.assertEqual(recipe.build(root,project,[],cpu_profile=True,profile_tag='test-A'),0)
                self.assertEqual(os.environ['MPC_PLUGIN_FOLDER'],'caller-owned-location')
            flags,folder=ast.literal_eval(marker.read_text())
            self.assertIn('-DFOCUS_CPU_PROFILE=1',flags)
            self.assertIn('-DFOCUS_CPU_PROFILE_TAG="test-A"',flags)
            self.assertEqual(Path(folder),(project/'build/cpu-profile-native-root').resolve())
            report=json.loads((project/'build/FreqHeads - VST - Focus DX/Content/CPU-PROFILE-BUILD.json').read_text())
            self.assertEqual(report['build_tag'],'test-A');self.assertTrue(report['diagnostic_only'])
            with self.assertRaises(ValueError):
                recipe.build(root,project,[],cpu_profile=True,profile_tag='../unsafe')


    def test_approximate_profile_is_explicit_and_shared(self):
        from unittest.mock import patch
        with patch.object(recipe,'build',return_value=0) as build:
            self.assertEqual(recipe.main(['--sdk','/owned/sdk','--approximate-cpu','--target','arm64']),0)
            self.assertTrue(build.call_args.kwargs['approximate_cpu'])
            self.assertEqual(build.call_args.args[2],['--target','arm64'])
        with patch('dsp_lab.cpp.run_mpc_build',return_value=1) as run:
            self.assertEqual(recipe.build(Path('/owned/sdk'),Path('/owned/project'),[],approximate_cpu=True),1)
            self.assertIn('-DFOCUS_APPROXIMATE_CPU=1',run.call_args.kwargs['extra_flags'])

    def test_cli_passes_explicit_release_optimization(self):
        from unittest.mock import patch
        with patch.object(recipe,'build',return_value=0) as build:
            self.assertEqual(recipe.main(['--sdk','/owned/sdk','--cpu-profile','--optimization','O3','--target','arm64']),0)
            self.assertEqual(build.call_args.kwargs['optimization'],'O3')
            self.assertTrue(build.call_args.kwargs['cpu_profile'])
            self.assertEqual(build.call_args.args[2],['--target','arm64'])

if __name__ == '__main__': unittest.main()
