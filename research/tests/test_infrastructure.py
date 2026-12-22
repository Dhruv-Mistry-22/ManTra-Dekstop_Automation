"""Infrastructure tests for ManTra research benchmarking framework.

All sample dicts in this file are artificial TEST FIXTURES only and are never
recorded as experimental results.
"""

import json
import tempfile
import unittest
from pathlib import Path

from research.baselines import (
    AblationEvaluator,
    EntityNormalizedSemanticEvaluator,
    FullManTraPipelineEvaluator,
    KeywordRuleEvaluator,
    SentenceTransformerZeroShotEvaluator,
    TfidfLinearSVCEvaluator,
    TfidfLogisticRegressionEvaluator,
)
from research.metrics.validation import (
    check_conversation_turn_order,
    check_split_class_coverage,
    detect_utterance_duplicates,
    enforce_isolated_db_path,
    load_valid_ontology_intents,
    serialize_raw_results,
    validate_experiment_config,
    validate_native_dataset,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY_PATH = REPO_ROOT / "research" / "reports" / "intent_ontology.json"
CONFIG_PATH = REPO_ROOT / "research" / "configs" / "experiment_config.yaml"
PROD_DB_PATH = REPO_ROOT / "data" / "mantra_v2.db"


def _make_test_fixture(**overrides):
    """Return a minimal valid artificial test fixture (NOT real research data)."""
    record = {
        "sample_id": "fixture_001",
        "utterance": "open chrome",
        "conversation_id": "conv_fixture_01",
        "turn_id": 1,
        "true_intent": "open_app",
        "true_entities": {"app": "chrome", "file": None, "folder": None, "text": None, "command": None},
        "entity_types": ["app"],
        "category": "Application Management",
        "phrasing_style": "direct",
        "negation": False,
        "ambiguity": False,
        "context_dependency": False,
        "destructive_risk": "none",
        "paraphrase_family_id": "fam_fixture_01",
        "annotation_status": "verified",
        "annotator_id": "test_fixture",
        "dataset_split": "train",
    }
    record.update(overrides)
    return record


class TestResearchInfrastructure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.valid_intents = load_valid_ontology_intents(ONTOLOGY_PATH)

    def test_ontology_has_37_production_intents(self):
        data = json.loads(ONTOLOGY_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data["total_production_intents"], 37)
        self.assertEqual(len(data["intents"]), 37)

    def test_schema_validation_passes_on_valid_fixture(self):
        errors = validate_native_dataset([_make_test_fixture()], self.valid_intents)
        self.assertEqual(errors, [])

    def test_missing_fields_and_invalid_label_detected(self):
        bad_missing = _make_test_fixture()
        del bad_missing["utterance"]
        bad_label = _make_test_fixture(sample_id="fixture_002", true_intent="nonexistent_intent")
        errors = validate_native_dataset([bad_missing, bad_label], self.valid_intents)
        self.assertTrue(any("missing fields" in e for e in errors))
        self.assertTrue(any("invalid true_intent" in e for e in errors))

    def test_duplicate_sample_id_detected(self):
        r1 = _make_test_fixture(sample_id="dup_01")
        r2 = _make_test_fixture(sample_id="dup_01", conversation_id="conv_fixture_02", paraphrase_family_id="fam_02")
        errors = validate_native_dataset([r1, r2], self.valid_intents)
        self.assertTrue(any("duplicate sample_id" in e for e in errors))

    def test_paraphrase_family_leakage_detected(self):
        r1 = _make_test_fixture(sample_id="f1", paraphrase_family_id="fam_shared", conversation_id="c1", dataset_split="train")
        r2 = _make_test_fixture(sample_id="f2", paraphrase_family_id="fam_shared", conversation_id="c2", dataset_split="test")
        errors = validate_native_dataset([r1, r2], self.valid_intents)
        self.assertTrue(any("Paraphrase-family leakage" in e for e in errors))

    def test_conversation_split_leakage_detected(self):
        r1 = _make_test_fixture(sample_id="c1", conversation_id="conv_shared", paraphrase_family_id="fam_1", dataset_split="train")
        r2 = _make_test_fixture(sample_id="c2", conversation_id="conv_shared", paraphrase_family_id="fam_2", dataset_split="dev", turn_id=2)
        errors = validate_native_dataset([r1, r2], self.valid_intents)
        self.assertTrue(any("Conversation split leakage" in e for e in errors))

    def test_isolated_db_path_enforcement(self):
        with self.assertRaises(ValueError):
            enforce_isolated_db_path(PROD_DB_PATH, PROD_DB_PATH)
        with tempfile.TemporaryDirectory() as tmpdir:
            safe_db = Path(tmpdir) / "exp_isolated.db"
            self.assertEqual(enforce_isolated_db_path(safe_db, PROD_DB_PATH), safe_db.resolve())

    def test_experiment_config_validation(self):
        cfg = validate_experiment_config(CONFIG_PATH)
        self.assertEqual(cfg["thresholds"]["hybrid_predict_cosine_threshold"], 0.38)
        self.assertEqual(cfg["thresholds"]["intent_module_confidence_threshold"], 0.40)
        self.assertFalse(cfg["isolation"]["allow_production_db_write"])
        self.assertFalse(cfg["tracks"]["public_nlu"]["combine_with_native"])

    def test_raw_result_serialization_in_temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = Path(tmpdir) / "raw" / "fixture_result.json"
            payload = {"fixture_only": True, "predictions": [{"sample_id": "fixture_001", "predicted_intent": "open_app"}]}
            written = serialize_raw_results(out_file, payload)
            self.assertTrue(written.exists())
            loaded = json.loads(written.read_text(encoding="utf-8"))
            self.assertEqual(loaded, payload)

    def test_baseline_interfaces_instantiate(self):
        evaluators = [
            KeywordRuleEvaluator(),
            TfidfLinearSVCEvaluator(),
            TfidfLogisticRegressionEvaluator(),
            SentenceTransformerZeroShotEvaluator(),
            EntityNormalizedSemanticEvaluator(),
            FullManTraPipelineEvaluator(isolated_db_path="research/results/raw/test_only.db"),
            AblationEvaluator(disabled_component="entity_normalization", isolated_db_path="research/results/raw/test_only.db"),
        ]
        self.assertEqual(len(evaluators), 7)

    def test_intent_reconciliation_csv_counts(self):
        import csv
        from collections import Counter

        csv_path = REPO_ROOT / "research" / "reports" / "intent_reconciliation.csv"
        with csv_path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 54)
        counts = Counter(r["discrepancy_type"] for r in rows)
        self.assertEqual(counts["Supported end-to-end"], 26)
        self.assertEqual(counts["Executable but absent from semantic examples"], 11)
        self.assertEqual(counts["Recognized but not executable"], 13)
        self.assertEqual(counts["An alias"], 3)
        self.assertEqual(counts["Unknown/unresolved"], 1)

    def test_conversation_turn_order_and_near_duplicate_detection(self):
        r1 = _make_test_fixture(sample_id="d1", utterance="open google chrome", conversation_id="c1", turn_id=1, paraphrase_family_id="f1", dataset_split="train")
        r2 = _make_test_fixture(sample_id="d2", utterance="open google chrom", conversation_id="c2", turn_id=2, paraphrase_family_id="f2", dataset_split="test")
        r3 = _make_test_fixture(sample_id="d3", utterance="open google chrom", conversation_id="c2", turn_id=1, paraphrase_family_id="f3", dataset_split="test")
        turn_errors = check_conversation_turn_order([r1, r2, r3])
        self.assertTrue(any("Out-of-order turn_id" in e for e in turn_errors))
        dup_errors = detect_utterance_duplicates([r1, r2])
        self.assertTrue(any("Cross-split near-duplicate" in e for e in dup_errors))

    def test_split_class_coverage_check(self):
        r1 = _make_test_fixture(sample_id="s1", true_intent="open_app", dataset_split="train")
        r2 = _make_test_fixture(sample_id="s2", true_intent="close_app", conversation_id="c2", paraphrase_family_id="f2", dataset_split="test")
        cov_errors = check_split_class_coverage([r1, r2], required_splits=("train", "dev", "test"))
        self.assertEqual(len(cov_errors), 3)


if __name__ == "__main__":
    unittest.main()
