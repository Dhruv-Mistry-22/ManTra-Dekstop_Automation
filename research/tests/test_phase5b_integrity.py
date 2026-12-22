"""Phase 5B ablation integrity tests."""

import json
import unittest
from pathlib import Path

from research.datasets.validation.validate_dataset import load_jsonl

REPO_ROOT = Path(__file__).resolve().parents[2]
P5B_DIR = REPO_ROOT / "research" / "experiments" / "phase_5b"
V2_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"


class TestPhase5BIntegrity(unittest.TestCase):
    def test_all_six_variants_use_identical_test_ids(self):
        expected = [r["example_id"] for r in load_jsonl(V2_DIR / "test.jsonl")]
        self.assertEqual(len(expected), 184)
        for p in sorted((P5B_DIR / "predictions").glob("B*.jsonl")):
            rows = load_jsonl(p)
            self.assertEqual([r["example_id"] for r in rows], expected, f"Mismatch in {p.name}")

    def test_component_tests_all_passed(self):
        comp = json.loads((P5B_DIR / "metrics" / "component_tests.json").read_text(encoding="utf-8"))
        self.assertTrue(all(x["pass"] for x in comp["entity_tests"]))
        self.assertTrue(all(x["pass"] for x in comp["negation_tests"]))
        self.assertTrue(all(comp["context_memory_tests"].values()))
        self.assertTrue(all(comp["adaptive_tests"].values()))


if __name__ == "__main__":
    unittest.main()
