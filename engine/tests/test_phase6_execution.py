import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from own_model.phase6_execution import PYTHON_SANDBOX_IMAGE, cleanup_docker_container, create_docker_cidfile, long_code_contract_harness, run_bounded_subprocess, validate_python_dependencies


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

    def test_sandbox_subprocess_output_is_bounded_while_streams_are_drained(self):
        script = (
            "import sys; "
            "sys.stdout.write('x' * 200000); "
            "sys.stdout.write('FAILED (failures=1)'); "
            "sys.stderr.write('y' * 200000)"
        )
        result = run_bounded_subprocess(
            [sys.executable, "-c", script],
            timeout_seconds=10,
            max_output_bytes=2048,
        )
        self.assertEqual(result["return_code"], 0)
        self.assertFalse(result["timed_out"])
        self.assertEqual(len(result["stdout"].encode("utf-8")), 2048)
        self.assertEqual(len(result["stderr"].encode("utf-8")), 2048)
        self.assertTrue(result["output_truncated"]["stdout"])
        self.assertTrue(result["output_truncated"]["stderr"])
        self.assertIn("FAILED (failures=1)", result["stdout"])

    def test_docker_cidfile_is_unique_and_cleanup_force_removes_container(self):
        cidfile = create_docker_cidfile()
        self.assertFalse(cidfile.exists())
        container_id = "a" * 64
        cidfile.write_text(container_id, encoding="ascii")
        with patch("own_model.phase6_execution.subprocess.run") as run:
            cleanup_docker_container(cidfile)
        run.assert_called_once()
        self.assertEqual(
            run.call_args.args[0],
            ["docker", "rm", "--force", container_id],
        )
        self.assertFalse(cidfile.exists())

    def test_docker_cleanup_ignores_invalid_container_id(self):
        cidfile = create_docker_cidfile()
        cidfile.write_text("not-a-container-id", encoding="ascii")
        with patch("own_model.phase6_execution.subprocess.run") as run:
            cleanup_docker_container(cidfile)
        run.assert_not_called()
        self.assertFalse(cidfile.exists())


    def test_sandbox_subprocess_timeout_is_reported(self):
        result = run_bounded_subprocess(
            [sys.executable, "-c", "import time; time.sleep(5)"],
            timeout_seconds=0.1,
        )
        self.assertTrue(result["timed_out"])
        self.assertNotEqual(result["return_code"], 0)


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
