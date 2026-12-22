"""Phase 5C.4 integrity tests: hashes, provenance, mappings, splits, and isolation."""

import csv
import hashlib
import json
import unittest
from pathlib import Path

from research.datasets.validation.validate_dataset import load_jsonl
from research.system_b.ontology import load_canonical_ontology

REPO_ROOT = Path(__file__).resolve().parents[2]
P5C = REPO_ROOT / "research" / "experiments" / "phase_5c"
P5C3 = REPO_ROOT / "research" / "experiments" / "phase_5c_3"
P5C4 = REPO_ROOT / "research" / "experiments" / "phase_5c_4"


class TestPhase5C4Integrity(unittest.TestCase):
    def test_protected_and_pilot_files_unchanged(self):
        snap = json.loads((P5C / "configs" / "protected_hashes.json").read_text(encoding="utf-8"))
        for rel, expected in snap["protected_sha256"].items():
            self.assertEqual(hashlib.sha256((REPO_ROOT / rel).read_bytes()).hexdigest(), expected)
        self.assertEqual(
            hashlib.sha256((P5C3 / "phase_5c_3_annotator_A.csv").read_bytes()).hexdigest(),
            "a9fac957529def569029ebd422b178eb17edb380ccd4c6126e009c5911360ffb",
        )
        self.assertEqual(
            hashlib.sha256((P5C3 / "phase_5c_3_annotator_B.csv").read_bytes()).hexdigest(),
            "282166bbcdf984ec5a45c6b5742ac546f168cee2694e86c04ef62bc26553f680",
        )

    def test_ai_annotation_schema_provenance_and_no_human_claim(self):
        prov = json.loads((P5C4 / "ai_annotation" / "ai_annotation_provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(prov["ai_model"], "gemini-3-flash-preview")
        self.assertFalse(prov["human_agreement_computed"])
        self.assertEqual(prov["annotation_status"], "ai_assisted_unverified_by_human")

        # Verify generator script never references hidden_reference_labels
        gen_src = (P5C4 / "ai_annotation" / "generate_ai_annotations.py").read_text(encoding="utf-8")
        self.assertNotIn("hidden_reference_labels", gen_src)

        with (P5C4 / "ai_annotation" / "ai_annotation.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 100)
        self.assertTrue(all(r["annotation_status"] == "ai_assisted_unverified_by_human" for r in rows))
        self.assertTrue(all(r["ai_rationale"].strip() for r in rows))

    def test_public_manifest_licenses_splits_and_mappings(self):
        manifest = json.loads((P5C4 / "public_dataset_manifest.json").read_text(encoding="utf-8"))
        for ds in ("hwu64", "clinc150", "banking77"):
            info = manifest["datasets"][ds]
            self.assertIn("license", info)
            self.assertIn("citation", info)
            norm_p = P5C4 / "public_data" / ds / f"normalized_{ds}.jsonl"
            self.assertEqual(hashlib.sha256(norm_p.read_bytes()).hexdigest(), info["sha256_normalized"])
            rows = load_jsonl(norm_p)
            self.assertEqual(len(rows), info["total"])

        # Validate label mappings only map to canonical 37 intents, oos, or unmappable
        valid_targets = set(load_canonical_ontology().keys()) | {"oos", "unmappable"}
        for fname in ("label_mapping_hwu64.json", "label_mapping_clinc150.json", "label_mapping_banking77.json"):
            m = json.loads((P5C4 / fname).read_text(encoding="utf-8"))
            for ext_lbl, entry in m["mappings"].items():
                self.assertIn(entry["mantra_intent"], valid_targets, f"Invalid mapping target in {fname}: {ext_lbl}")


if __name__ == "__main__":
    unittest.main()
