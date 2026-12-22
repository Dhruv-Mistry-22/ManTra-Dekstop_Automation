"""Phase 5C integrity tests: protected hashes, challenge manifest, and predictions."""

import hashlib
import json
import unittest
from pathlib import Path

from research.datasets.validation.validate_dataset import load_jsonl

REPO_ROOT = Path(__file__).resolve().parents[2]
P5C_DIR = REPO_ROOT / "research" / "experiments" / "phase_5c"


class TestPhase5CIntegrity(unittest.TestCase):
    def test_protected_files_hashes_unchanged(self):
        snap = json.loads((P5C_DIR / "configs" / "protected_hashes.json").read_text(encoding="utf-8"))
        for rel_path, expected_hash in snap["protected_sha256"].items():
            actual = hashlib.sha256((REPO_ROOT / rel_path).read_bytes()).hexdigest()
            self.assertEqual(actual, expected_hash, f"Protected file modified: {rel_path}")

    def test_challenge_manifest_and_prediction_ids(self):
        manifest = json.loads((P5C_DIR / "dataset" / "challenge_manifest.json").read_text(encoding="utf-8"))
        chal_path = P5C_DIR / "dataset" / "robustness_challenge_v1.jsonl"
        self.assertEqual(hashlib.sha256(chal_path.read_bytes()).hexdigest(), manifest["sha256"])
        chal_ids = [r["challenge_id"] for r in load_jsonl(chal_path)]
        self.assertEqual(len(chal_ids), 124)
        for pfile in sorted((P5C_DIR / "predictions").glob("*.jsonl")):
            pids = [r["challenge_id"] for r in load_jsonl(pfile)]
            self.assertEqual(pids, chal_ids, f"Prediction IDs mismatch in {pfile.name}")


if __name__ == "__main__":
    unittest.main()
