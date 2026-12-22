"""Phase 4 integrity and anti-leakage tests."""

import hashlib
import json
import unittest
from pathlib import Path

from research.datasets.validation.validate_dataset import load_jsonl

REPO_ROOT = Path(__file__).resolve().parents[2]
P4_DIR = REPO_ROOT / "research" / "experiments" / "phase_4"
V2_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"


class TestPhase4Integrity(unittest.TestCase):
    def test_dataset_and_system_b_hashes_unchanged(self):
        frozen = json.loads((P4_DIR / "configs" / "frozen_environment.json").read_text(encoding="utf-8"))
        for fname, expected in frozen["dataset_checksums_sha256"].items():
            actual = hashlib.sha256((V2_DIR / fname).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, f"Dataset hash changed for {fname}")
        for fname, expected in frozen["system_b_sha256"].items():
            actual = hashlib.sha256((REPO_ROOT / "research" / "system_b" / fname).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, f"System B hash changed for {fname}")

    def test_all_systems_evaluated_on_identical_held_out_test_ids(self):
        test_recs = load_jsonl(V2_DIR / "test.jsonl")
        expected_ids = [r["example_id"] for r in test_recs]
        self.assertEqual(len(expected_ids), 184)
        for sys_name in (
            "baseline_a_keyword",
            "baseline_b_tfidf_svm",
            "baseline_c_minilm_raw",
            "system_a_original",
            "system_b_candidate",
        ):
            pred_path = P4_DIR / "predictions" / f"{sys_name}.jsonl"
            preds = load_jsonl(pred_path)
            self.assertEqual([p["example_id"] for p in preds], expected_ids, f"Test IDs mismatch for {sys_name}")

    def test_isolated_databases_used(self):
        self.assertTrue((P4_DIR / "logs" / "sys_b_isolated.db").exists())
        self.assertTrue((P4_DIR / "logs" / "sys_a_isolated.db").exists())


if __name__ == "__main__":
    unittest.main()
