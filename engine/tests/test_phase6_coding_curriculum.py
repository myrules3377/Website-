import json
import tempfile
import unittest
from pathlib import Path

from own_model.phase6_coding_curriculum import records, write_records


class Phase6CodingCurriculumTests(unittest.TestCase):
    def test_curriculum_has_distinct_multifile_debug_and_continuation_records(self):
        rows = records()
        self.assertGreaterEqual(len(rows), 100)
        self.assertEqual(len({row["text"] for row in rows}), len(rows))
        self.assertEqual(
            {kind: sum(row["category"] == f"phase6-{kind}" for row in rows)
             for kind in ("multi-file", "debugging", "continuation")},
            {"multi-file": 48, "debugging": 48, "continuation": 48},
        )
        self.assertTrue(all(row["source"] and row["license"] for row in rows))
        self.assertTrue(all(row["language"] == "programming-code" for row in rows))

    def test_output_report_hash_and_heldout_separation(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "phase6.jsonl"
            report = write_records(output)
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(report["total"], len(rows))
            self.assertFalse(report["held_out_acceptance_tasks_included"])
            self.assertEqual(len(report["sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
