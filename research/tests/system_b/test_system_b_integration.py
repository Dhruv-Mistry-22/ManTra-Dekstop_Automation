"""Integration tests for System B using real offline all-MiniLM-L6-v2 embeddings."""

import tempfile
import unittest
from pathlib import Path

from research.system_b import SafeExecutionRouter, SystemBClassifier


class TestSystemBIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls._tmp.name) / "sys_b_integration.db"
        cls.clf = SystemBClassifier(isolated_db_path=cls.db_path)
        cls.router = SafeExecutionRouter()
        cls.clf.fit([
            {"sample_id": "tr_1", "utterance": "open chrome", "true_intent": "open_app", "dataset_split": "train"}
        ])

    @classmethod
    def tearDownClass(cls):
        cls.clf.close()
        cls._tmp.cleanup()

    def setUp(self):
        self.clf.reset()

    def test_fit_rejects_test_split(self):
        with self.assertRaises(ValueError):
            self.clf.fit([{"sample_id": "bad", "utterance": "open chrome", "true_intent": "open_app", "dataset_split": "test"}])

    def test_app_alias_and_entity_extraction(self):
        pred = self.clf.predict_one("switch to chrome", split="test")
        self.assertEqual(pred.intent, "open_app")
        self.assertEqual(pred.entity, "chrome")

    def test_single_pass_negation_preserves_underlying_intent_and_blocks(self):
        pred = self.clf.predict_one("Do not shut down the computer", split="test")
        self.assertTrue(pred.negated)
        self.assertEqual(pred.intent, "negated_shutdown_system")
        route = self.router.route(pred)
        self.assertEqual(route.status, "blocked_negation")
        self.assertFalse(route.executed)

    def test_oos_vs_ambiguous_separation(self):
        pred_oos = self.clf.predict_one("what is the weather in tokyo tomorrow", split="test")
        self.assertEqual(pred_oos.intent, "oos")
        self.assertTrue(pred_oos.is_oos)

        pred_amb = self.clf.predict_one("open it", split="test")
        self.assertEqual(pred_amb.intent, "ambiguous")
        self.assertTrue(pred_amb.is_ambiguous)

    def test_multi_turn_context_resolution_and_deterministic_reset(self):
        self.clf.memory.update("opened", "app", "chrome")
        pred_ctx = self.clf.predict_one("open it", split="test")
        self.assertEqual(pred_ctx.intent, "open_app")
        self.assertEqual(pred_ctx.entity, "chrome")

        self.clf.reset()
        pred_after_reset = self.clf.predict_one("open it", split="test")
        self.assertEqual(pred_after_reset.intent, "ambiguous")

    def test_conflicting_memory_produces_ambiguous_and_blocks_router(self):
        self.clf.memory.update("opened", "app", "chrome")
        self.clf.memory.update("created", "file", "report.pdf")
        pred = self.clf.predict_one("open it", split="test")
        self.assertEqual(pred.intent, "ambiguous")
        self.assertTrue(pred.is_ambiguous)
        route = self.router.route(pred)
        self.assertEqual(route.status, "clarification_required")
        self.assertFalse(route.executed)

    def test_standalone_not_produces_non_executable_ambiguous_and_blocks(self):
        pred = self.clf.predict_one("not", split="test")
        self.assertTrue(pred.negated)
        self.assertTrue(pred.is_ambiguous)
        self.assertEqual(pred.intent, "negated_unknown")
        route = self.router.route(pred)
        self.assertEqual(route.status, "blocked_negation")
        self.assertFalse(route.executed)

    def test_oos_calibration_split_guards_and_determinism(self):
        with self.assertRaises(ValueError):
            self.clf.calibrate_oos_threshold(
                [{"sample_id": "tr", "utterance": "open chrome", "true_intent": "open_app", "dataset_split": "train"}],
                [0.35, 0.40],
            )
        with self.assertRaises(ValueError):
            self.clf.calibrate_oos_threshold(
                [{"sample_id": "te", "utterance": "open chrome", "true_intent": "open_app", "dataset_split": "test"}],
                [0.35, 0.40],
            )
        # Empty dev handled safely without raising
        prev_t = self.clf.oos_threshold
        self.assertEqual(self.clf.calibrate_oos_threshold([], [0.35, 0.40]), prev_t)

        dev_data = [
            {"sample_id": "d1", "utterance": "open chrome", "true_intent": "open_app", "dataset_split": "dev"},
            {"sample_id": "d2", "utterance": "what is the weather in paris", "true_intent": "oos", "dataset_split": "dev"},
        ]
        t1 = self.clf.calibrate_oos_threshold(dev_data, [0.35, 0.38, 0.45])
        t2 = self.clf.calibrate_oos_threshold(dev_data, [0.35, 0.38, 0.45])
        self.assertEqual(t1, t2)
        self.clf.oos_threshold = prev_t

    def test_cold_warm_determinism_and_no_state_mutation(self):
        with tempfile.TemporaryDirectory() as tmp2:
            cold_clf = SystemBClassifier(isolated_db_path=Path(tmp2) / "cold.db")
            try:
                p_cold = cold_clf.predict_one("create file report.txt", split="test")
                p_warm = cold_clf.predict_one("create file report.txt", split="test")
                self.assertEqual(p_cold.intent, p_warm.intent)
                self.assertAlmostEqual(p_cold.confidence, p_warm.confidence, places=5)
                self.assertEqual(len(cold_clf.memory), 0)
            finally:
                cold_clf.close()


if __name__ == "__main__":
    unittest.main()
