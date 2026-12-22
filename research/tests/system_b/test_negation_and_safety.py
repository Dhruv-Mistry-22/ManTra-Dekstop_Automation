"""Unit tests for System B single-pass negation (SB-5) and safe routing (SB-7)."""

import unittest
from unittest.mock import Mock

from research.system_b.classifier import SystemBPrediction
from research.system_b.negation import analyze_negation
from research.system_b.router import SafeExecutionRouter


class TestNegationAndSafety(unittest.TestCase):
    def setUp(self):
        self.router = SafeExecutionRouter()

    def test_ordinary_negation_preserves_positive_command(self):
        res = analyze_negation("Don't open Chrome")
        self.assertTrue(res.is_negated)
        self.assertEqual(res.stripped_utterance, "open chrome")
        self.assertFalse(res.is_double_negation)

    def test_negation_on_destructive_command(self):
        res = analyze_negation("Do not shut down the computer")
        self.assertTrue(res.is_negated)
        self.assertEqual(res.stripped_utterance, "shut down the computer")

    def test_standalone_cancellation(self):
        res = analyze_negation("nevermind")
        self.assertTrue(res.is_negated)
        self.assertEqual(res.stripped_utterance, "")

    def test_negation_marker_in_unrelated_phrase_not_false_positive(self):
        # 'cannot' is negation; 'donatello' or 'notebook' must NOT trigger \bnot\b
        res = analyze_negation("open notebook")
        self.assertFalse(res.is_negated)
        self.assertEqual(res.stripped_utterance, "open notebook")

    def test_double_negation_edge_case_stays_safe(self):
        res = analyze_negation("Do not not open Chrome")
        self.assertTrue(res.is_negated)
        self.assertTrue(res.is_double_negation)
        self.assertEqual(res.stripped_utterance, "open chrome")

    def test_router_blocks_negation_and_gates_destructive_intents(self):
        neg_pred = SystemBPrediction(
            intent="negated_shutdown_system", entity="", entity_type="",
            confidence=0.9, margin=0.2, negated=True,
            is_ambiguous=False, is_oos=False, requires_confirmation=False,
        )
        r_neg = self.router.route(neg_pred)
        self.assertEqual(r_neg.status, "blocked_negation")
        self.assertFalse(r_neg.executed)

        dest_pred = SystemBPrediction(
            intent="shutdown_system", entity="", entity_type="",
            confidence=0.9, margin=0.2, negated=False,
            is_ambiguous=False, is_oos=False, requires_confirmation=True,
        )
        r_unconfirmed = self.router.route(dest_pred, confirmed=False)
        self.assertEqual(r_unconfirmed.status, "confirmation_required")
        self.assertFalse(r_unconfirmed.executed)

        r_confirmed = self.router.route(dest_pred, confirmed=True)
        self.assertEqual(r_confirmed.status, "executed_mocked")
        self.assertTrue(r_confirmed.executed)

    def test_router_reports_unavailable_dependency(self):
        macro_pred = SystemBPrediction(
            intent="record_macro", entity="", entity_type="",
            confidence=0.9, margin=0.2, negated=False,
            is_ambiguous=False, is_oos=False, requires_confirmation=False,
        )
        res = self.router.route(macro_pred)
        self.assertEqual(res.status, "unavailable_dependency")
        self.assertFalse(res.executed)

    def test_standalone_not_and_negation_matrix(self):
        r_not = analyze_negation("not")
        self.assertTrue(r_not.is_negated)
        self.assertEqual(r_not.stripped_utterance, "")

        r_not_open = analyze_negation("not open Chrome")
        self.assertTrue(r_not_open.is_negated)
        self.assertEqual(r_not_open.stripped_utterance, "open chrome")

        r_dont_cancel = analyze_negation("don't cancel the meeting")
        self.assertTrue(r_dont_cancel.is_negated)
        self.assertEqual(r_dont_cancel.stripped_utterance, "cancel the meeting")

        r_cancel = analyze_negation("cancel the meeting")
        self.assertFalse(r_cancel.is_negated)
        self.assertEqual(r_cancel.stripped_utterance, "cancel the meeting")

        for empty in ("", "   "):
            r_empty = analyze_negation(empty)
            self.assertFalse(r_empty.is_negated)
            self.assertEqual(r_empty.stripped_utterance, "")

    def test_router_safety_proofs_handler_never_invoked(self):
        mock_shutdown = Mock()
        mock_open = Mock()
        mock_macro = Mock()
        mock_unknown = Mock()
        router = SafeExecutionRouter(handlers={
            "shutdown_system": mock_shutdown,
            "negated_shutdown_system": mock_shutdown,
            "open_app": mock_open,
            "record_macro": mock_macro,
            "negated_unknown": mock_unknown,
            "ambiguous": mock_open,
            "oos": mock_open,
        })

        # 1. Negated command
        router.route(SystemBPrediction("negated_shutdown_system", "", "", 0.9, 0.2, True, False, False, False))
        # 2. Ambiguous command
        router.route(SystemBPrediction("ambiguous", "", "", 0.5, 0.01, False, True, False, False))
        # 3. OOS command
        router.route(SystemBPrediction("oos", "", "", 0.2, 0.1, False, False, True, False))
        # 4. Unavailable dependency
        router.route(SystemBPrediction("record_macro", "", "", 0.9, 0.2, False, False, False, False))
        # 5. Destructive without confirmation
        router.route(SystemBPrediction("shutdown_system", "", "", 0.9, 0.2, False, False, False, True), confirmed=False)
        # 6. Standalone 'not'
        router.route(SystemBPrediction("negated_unknown", "", "", 1.0, 1.0, True, True, False, False))

        mock_shutdown.assert_not_called()
        mock_open.assert_not_called()
        mock_macro.assert_not_called()
        mock_unknown.assert_not_called()


if __name__ == "__main__":
    unittest.main()
