"""Unit tests for System B ontology parity (SB-1..SB-4) and entity normalization."""

import unittest

from research.system_b.entities import extract_entities, normalize_utterance
from research.system_b.ontology import (
    ALIAS_MAP,
    NORMALIZED_EXAMPLES_37,
    load_canonical_ontology,
    resolve_alias,
)


class TestOntologyAndEntities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ontology = load_canonical_ontology()

    def test_sb1_sb2_all_37_intents_have_normalized_examples(self):
        self.assertEqual(len(self.ontology), 37)
        self.assertEqual(set(NORMALIZED_EXAMPLES_37.keys()), set(self.ontology.keys()))
        for intent, examples in NORMALIZED_EXAMPLES_37.items():
            self.assertGreaterEqual(len(examples), 3, f"{intent} has < 3 examples")

    def test_sb3_unavailable_handlers_marked_non_executable(self):
        for unavailable in ("record_macro", "stop_macro", "play_macro", "read_screen"):
            self.assertFalse(self.ontology[unavailable].execution_available)

    def test_sb4_alias_normalization(self):
        self.assertEqual(resolve_alias("switch_app"), "open_app")
        self.assertEqual(resolve_alias("open_file"), "open_file_folder")
        self.assertEqual(resolve_alias("list_directory"), "list_files")
        self.assertEqual(resolve_alias("open_app"), "open_app")
        self.assertEqual(len(ALIAS_MAP), 3)

    def test_entity_extraction_and_normalization(self):
        norm, ents = normalize_utterance("move report.txt to downloads")
        self.assertEqual(ents["file"], "report.txt")
        self.assertEqual(ents["folder"], "downloads")
        self.assertEqual(norm, "move [FILE] to [FOLDER]")

    def test_entity_extraction_negative_no_entities(self):
        norm, ents = normalize_utterance("show cpu usage")
        self.assertEqual(ents, {"app": "", "file": "", "folder": ""})
        self.assertEqual(norm, "show cpu usage")

    def test_multi_dot_extensions_and_no_folder_overlap(self):
        for fname in ("archive.tar.gz", "backup.sql.gz", "project.test.config.json"):
            norm, ents = normalize_utterance(f"delete {fname}")
            self.assertEqual(ents["file"], fname)
            self.assertEqual(ents["folder"], "")
            self.assertEqual(norm, "delete [FILE]")

        norm_notes, ents_notes = normalize_utterance("delete notes.txt")
        self.assertEqual(ents_notes["file"], "notes.txt")
        self.assertEqual(ents_notes["folder"], "")
        self.assertEqual(norm_notes, "delete [FILE]")

    def test_ordinary_words_not_extracted_as_folders(self):
        norm, ents = normalize_utterance("my work on notes is done")
        self.assertEqual(ents["folder"], "")
        self.assertEqual(norm, "my work on notes is done")

    def test_windows_paths_with_spaces_nested_and_quoted(self):
        norm1, ents1 = normalize_utterance(r"open C:\Users\Test User\Documents\report.pdf")
        self.assertEqual(ents1["file"], r"c:\users\test user\documents\report.pdf")
        self.assertEqual(ents1["folder"], "")
        self.assertEqual(norm1, "open [FILE]")

        norm2, ents2 = normalize_utterance(r'open "C:\Users\Test User\My Projects\report.pdf"')
        self.assertEqual(ents2["file"], r"c:\users\test user\my projects\report.pdf")
        self.assertEqual(norm2, "open [FILE]")

        norm3, ents3 = normalize_utterance(r'open "C:\Users\Test User\My Folder"')
        self.assertEqual(ents3["folder"], r"c:\users\test user\my folder")
        self.assertEqual(ents3["file"], "")
        self.assertEqual(norm3, "open [FOLDER]")


if __name__ == "__main__":
    unittest.main()
