import unittest

from own_model.phase6_execution import PYTHON_SANDBOX_IMAGE, long_code_contract_harness, validate_python_dependencies


class Phase6ExecutionTests(unittest.TestCase):
    def test_long_code_harness_has_independent_behavioral_contracts(self):
        harness = long_code_contract_harness()
        required = (
            "test_normalize_whitespace", "test_slugify", "test_chunk_text",
            "test_safe_divide", "test_deep_merge_dicts", "test_parse_key_value_lines",
            "test_is_palindrome", "test_unique_preserve_order", "test_main_is_json_serializable",
        )
        for name in required:
            self.assertIn(name, harness)
        self.assertIn("unittest.TextTestRunner", harness)
        self.assertIn("generated_long_code", harness)

    def test_sandbox_image_is_pinned_to_an_immutable_digest(self):
        self.assertRegex(PYTHON_SANDBOX_IMAGE, r"^python:3\.11-slim@sha256:[0-9a-f]{64}$")

    def test_accepts_stdlib_and_local_modules(self):
        result = validate_python_dependencies({
            "pkg/__init__.py": "",
            "pkg/core.py": "import json\nfrom pathlib import Path\nfrom pkg.helpers import run\n",
            "pkg/helpers.py": "def run():\n    return 1\n",
        })
        self.assertEqual(result["status"], "passed", result["errors"])

    def test_rejects_missing_submodule_inside_existing_local_package(self):
        result = validate_python_dependencies({
            "pkg/__init__.py": "",
            "pkg/core.py": "from pkg.missing import run\n",
        })
        self.assertEqual(result["status"], "failed")
        self.assertTrue(any("pkg.missing" in item for item in result["errors"]))

    def test_rejects_unresolved_external_dependency(self):
        result = validate_python_dependencies({"main.py": "import requests\n"})
        self.assertEqual(result["status"], "failed")
        self.assertTrue(any("requests" in item for item in result["errors"]))

    def test_reports_syntax_error(self):
        result = validate_python_dependencies({"main.py": "def broken(:\n    pass\n"})
        self.assertEqual(result["status"], "failed")
        self.assertTrue(any("syntax error" in item for item in result["errors"]))


if __name__ == "__main__":
    unittest.main()
