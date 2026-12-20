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

if __name__ == '__main__': unittest.main()
