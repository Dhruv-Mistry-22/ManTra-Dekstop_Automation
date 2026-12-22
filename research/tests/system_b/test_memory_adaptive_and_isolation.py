"""Unit tests for isolated memory, adaptive learning, DB isolation, and reset."""

import tempfile
import unittest
from pathlib import Path

from research.system_b.adaptive import PROD_DB_PATH, ResearchCorrectionStore
from research.system_b.memory import ResearchMemoryBank


class TestMemoryAdaptiveAndIsolation(unittest.TestCase):
    def test_prod_db_rejected(self):
        with self.assertRaises(ValueError):
            ResearchCorrectionStore(db_path=PROD_DB_PATH)

    def test_adaptive_learning_frequency_gate_and_write_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "isolated.db"
            store = ResearchCorrectionStore(db_path=db, allow_writes=True)
            try:
                store.store_correction("boot up chrome", "unknown", "open_app")
                # Frequency=1 must NOT trigger override
                self.assertIsNone(store.check_correction("boot up chrome"))
                # Frequency=2 triggers override
                store.store_correction("boot up chrome", "unknown", "open_app")
                self.assertEqual(store.check_correction("boot up chrome"), "open_app")
                store.reset()
                self.assertIsNone(store.check_correction("boot up chrome"))
            finally:
                store.close()

            ro_store = ResearchCorrectionStore(db_path=db, allow_writes=False)
            try:
                with self.assertRaises(RuntimeError):
                    ro_store.store_correction("x", "y", "z")
            finally:
                ro_store.close()

    def test_memory_bank_multi_turn_and_reset(self):
        mem = ResearchMemoryBank(maxlen=10)
        self.assertIsNone(mem.resolve_pronoun("it"))
        mem.update("opened", "app", "chrome")
        self.assertEqual(mem.resolve_pronoun("it"), "chrome")
        self.assertEqual(mem.resolve_pronoun("the app"), "chrome")
        mem.reset()
        self.assertEqual(len(mem), 0)
        self.assertIsNone(mem.resolve_pronoun("it"))

    def test_memory_bank_single_type_multiple_and_conflicting_types(self):
        mem = ResearchMemoryBank(maxlen=10)
        # File only
        mem.update("created", "file", "report.pdf")
        self.assertEqual(mem.resolve_pronoun("it"), "report.pdf")
        mem.reset()

        # Folder only
        mem.update("created", "folder", "downloads")
        self.assertEqual(mem.resolve_pronoun("it"), "downloads")
        mem.reset()

        # Multiple entries of same type -> most recent
        mem.update("opened", "app", "chrome")
        mem.update("opened", "app", "firefox")
        self.assertEqual(mem.resolve_pronoun("it"), "firefox")

        # App + file conflict -> untyped 'it' returns None (ambiguous)
        mem.update("created", "file", "report.pdf")
        self.assertIsNone(mem.resolve_pronoun("it"))
        # Typed phrases still resolve unambiguously
        self.assertEqual(mem.resolve_pronoun("the app"), "firefox")
        self.assertEqual(mem.resolve_pronoun("the file"), "report.pdf")

        # File + folder conflict
        mem.reset()
        mem.update("created", "file", "a.txt")
        mem.update("created", "folder", "backup")
        self.assertIsNone(mem.resolve_pronoun("it"))

    def test_cross_instance_memory_isolation(self):
        m1 = ResearchMemoryBank()
        m2 = ResearchMemoryBank()
        m1.update("opened", "app", "chrome")
        self.assertEqual(m1.resolve_pronoun("it"), "chrome")
        self.assertIsNone(m2.resolve_pronoun("it"))
        m1.reset()
        self.assertIsNone(m1.resolve_pronoun("it"))


if __name__ == "__main__":
    unittest.main()
