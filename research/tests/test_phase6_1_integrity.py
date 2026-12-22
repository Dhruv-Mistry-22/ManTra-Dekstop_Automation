"""Phase 6.1 integrity tests: hashes, Track A/B/C counts, and metric regeneration."""

import json
import unittest
from pathlib import Path

from sklearn.metrics import accuracy_score

from research.datasets.validation.validate_dataset import load_jsonl

REPO_ROOT = Path(__file__).resolve().parents[2]
P6 = REPO_ROOT / "research" / "experiments" / "phase_6"
P5C4 = REPO_ROOT / "research" / "experiments" / "phase_5c_4"


class TestPhase61Integrity(unittest.TestCase):
    def test_reproducibility_manifest_verified(self):
        m = json.loads((P6 / "phase_6_1_reproducibility_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(m["protected_hashes_verified"])
        self.assertTrue(m["post_execution_protected_hashes_verified"])

    def test_track_a_and_c_metrics_regenerate_from_saved_predictions(self):
        ta = json.loads((P6 / "phase_6_1_track_a_results.json").read_text(encoding="utf-8"))
        self.assertEqual(ta["n"], 36)
        hwu_vol = [r for r in load_jsonl(P5C4 / "public_data" / "hwu64" / "normalized_hwu64.jsonl") if r["split"] == "test" and r["mapped_mantra_intent"] != "oos"]
        y_a = [r["mapped_mantra_intent"] for r in hwu_vol]
        preds_sb = load_jsonl(P6 / "phase_6_1_raw_predictions" / "track_a_system_b_frozen.jsonl")
        self.assertEqual(round(float(accuracy_score(y_a, [p["predicted_intent"] for p in preds_sb])), 4), ta["systems"]["system_b_frozen"]["accuracy"])

        tc = json.loads((P6 / "phase_6_1_track_c_results.json").read_text(encoding="utf-8"))
        for ds in ("clinc150", "hwu64", "banking77"):
            rows = load_jsonl(P6 / "phase_6_1_raw_predictions" / f"track_c_{ds}.jsonl")
            self.assertEqual(len(rows), tc[ds]["n_test_full"])
            acc_svm = round(float(accuracy_score([r["true"] for r in rows], [r["tfidf_svm"] for r in rows])), 4)
            self.assertEqual(acc_svm, tc[ds]["full"]["tfidf_svm"]["accuracy"])


if __name__ == "__main__":
    unittest.main()
