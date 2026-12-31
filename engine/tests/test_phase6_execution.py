import unittest

from own_model.phase6_execution import validate_python_dependencies


class Phase6ExecutionTests(unittest.TestCase):
    def test_accepts_stdlib_and_local_modules(self):
        result = validate_python_dependencies({
            "pkg/__init__.py": "",
            "pkg/core.py": "import json\nfrom pathlib import Path\nfrom pkg.helpers import run\n",
            "pkg/helpers.py": "def run():\n    return 1\n",
        })
        self.assertEqual(result["status"], "passed", result["errors"])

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
