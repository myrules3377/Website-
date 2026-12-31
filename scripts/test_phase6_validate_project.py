import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).with_name("phase6_validate_project.py")
SPEC = importlib.util.spec_from_file_location("phase6_validator", MODULE)
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)

class ValidatorTests(unittest.TestCase):
    def test_python_syntax_and_hash_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("def answer():\n    return 42\n", encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertTrue(report["passed"])
            self.assertEqual(len(report["files"][0]["sha256"]), 64)
            self.assertEqual(report["substantive_lines"], 2)

    def test_invalid_python_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "broken.py").write_text("def broken(:\n", encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("Python syntax" in e["message"] for e in report["errors"]))

    def test_missing_html_reference_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text('<script src="./missing.js"></script>', encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("required local reference not found" in e["message"] for e in report["errors"]))

    def test_symlink_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            external = Path(outside)
            (external / "secret.py").write_text("value = 1\n", encoding="utf-8")
            (root / "linked-dir").symlink_to(external, target_is_directory=True)
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("symbolic links" in e["message"] for e in report["errors"]))

    def test_symlink_project_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            real = base / "real"
            real.mkdir()
            link = base / "root-link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ValueError):
                VALIDATOR.validate(link)

if __name__ == "__main__":
    unittest.main()
