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
            self.assertTrue(report["passed"])
            self.assertTrue(any("not found" in w["message"] for w in report["warnings"]))

if __name__ == "__main__":
    unittest.main()
