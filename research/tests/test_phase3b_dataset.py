"""Tests for Phase 3B native dataset artifacts, checksums, and zero leakage."""

import hashlib
import json
import unittest
from pathlib import Path

from research.datasets.validation.validate_dataset import load_jsonl, validate_records

REPO_ROOT = Path(__file__).resolve().parents[2]
NATIVE_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra"
MANIFEST_PATH = REPO_ROOT / "research" / "datasets" / "split_manifests" / "split_manifest.json"


class TestPhase3BDataset(unittest.TestCase):
    def test_native_dataset_passes_all_validation_checks(self):
        recs = load_jsonl(NATIVE_DIR / "raw_candidates.jsonl")
        summary = validate_records(recs)
        self.assertEqual(summary["errors"], [])
        self.assertEqual(summary["paraphrase_family_leaks"], 0)
        self.assertEqual(summary["conversation_leaks"], 0)
        self.assertEqual(summary["exact_cross_split_duplicates"], [])
        self.assertEqual(summary["near_cross_split_duplicates"], [])
        self.assertEqual(summary["missing_37_intents_by_split"], {})

    def test_split_manifest_checksums_and_non_human_status(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for fname, expected_hash in manifest["checksums_sha256"].items():
            actual_hash = hashlib.sha256((NATIVE_DIR / fname).read_bytes()).hexdigest()
            self.assertEqual(actual_hash, expected_hash, f"Checksum mismatch for {fname}")

        recs = load_jsonl(NATIVE_DIR / "raw_candidates.jsonl")
        self.assertTrue(all(r["annotation_status"] == "candidate_unreviewed" for r in recs))

    def test_v2_expanded_dataset_integrity_and_v1_preserved(self):
        v1_recs = load_jsonl(NATIVE_DIR / "raw_candidates.jsonl")
        self.assertEqual(len(v1_recs), 299)

        v2_dir = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"
        v2_raw = v2_dir / "raw_candidates.jsonl"
        self.assertNotIn(b"\r\n", v2_raw.read_bytes())
        v2_recs = load_jsonl(v2_raw)
        self.assertEqual(len(v2_recs), 939)
        summary = validate_records(v2_recs)
        self.assertEqual(summary["errors"], [])
        self.assertEqual(summary["paraphrase_family_leaks"], 0)
        self.assertEqual(summary["conversation_leaks"], 0)
        self.assertEqual(summary["exact_cross_split_duplicates"], [])
        self.assertEqual(summary["near_cross_split_duplicates"], [])
        self.assertEqual(summary["missing_37_intents_by_split"], {})
        self.assertTrue(all(r["annotation_status"] == "candidate_unreviewed" for r in v2_recs))


if __name__ == "__main__":
    unittest.main()
