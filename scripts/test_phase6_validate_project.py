import importlib.util
import tempfile
import unittest
from unittest.mock import patch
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

    def test_noop_and_constant_filler_do_not_count_as_substantive(self):
        source = (
            "def empty():\n"
            "    pass\n"
            "def placeholder():\n"
            "    return None\n"
            "unused = 123\n"
            "def useful(value):\n"
            "    return value + 1\n"
        )
        self.assertEqual(
            VALIDATOR.substantive_lines(source),
            ["def empty():", "def placeholder():", "def useful(value):", "return value + 1"],
        )

    def test_javascript_string_statement_is_not_counted_as_python_docstring(self):
        self.assertEqual(
            VALIDATOR.substantive_lines('"use strict";\n', ".js"),
            ['"use strict";'],
        )

    def test_missing_dynamic_import_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.mjs").write_text('void import("./lazy.js");\n', encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("required local reference not found" in e["message"] for e in report["errors"]))

    def test_bare_package_import_is_not_treated_as_local_project_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.mjs").write_text('import React from "react";\n', encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertTrue(report["passed"], report["errors"])

    def test_missing_javascript_module_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.mjs").write_text('import "./missing.js";\n', encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("required local reference not found" in e["message"] for e in report["errors"]))

    def test_bare_javascript_package_import_is_not_treated_as_local_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.mjs").write_text('import React from "react";\nexport default React;\n', encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertTrue(report["passed"], report["errors"])

    def test_missing_css_url_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "styles.css").write_text("body { background: url('./missing.png'); }\n", encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("required local reference not found" in e["message"] for e in report["errors"]))

    def test_invalid_typescript_syntax_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "broken.ts").write_text("const answer: = 42;\n", encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any(e["file"] == "broken.ts" for e in report["errors"]))

    def test_invalid_css_syntax_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "broken.css").write_text("body { color: red;\n", encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("css" in e["message"].lower() or "unclosed" in e["message"].lower() for e in report["errors"]))

    def test_project_secret_is_rejected_without_echoing_secret_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret = "ghp_abcdefghijklmnopqrstuvwxyz123456"
            (root / "config.txt").write_text(f"token = '{secret}'\n", encoding="utf-8")
            report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            rendered = str(report)
            self.assertNotIn(secret, rendered)
            self.assertTrue(any("credential-like secret detected" in e["message"] for e in report["errors"]))

    def test_oversized_project_file_is_rejected_before_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "large.txt").write_text("1234567890", encoding="utf-8")
            with patch.object(VALIDATOR, "MAX_FILE_BYTES", 8):
                report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("file exceeds" in e["message"] for e in report["errors"]))

    def test_project_entry_limit_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("a", encoding="utf-8")
            (root / "b.txt").write_text("b", encoding="utf-8")
            with patch.object(VALIDATOR, "MAX_PROJECT_ENTRIES", 1):
                report = VALIDATOR.validate(root)
            self.assertFalse(report["passed"])
            self.assertTrue(any("entry safety limit" in e["message"] for e in report["errors"]))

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
