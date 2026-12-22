# Duplicate & Leakage Report (Phase 3B)

- **Total Records Checked:** 299
- **Paraphrase-Family Cross-Split Leaks:** 0
- **Conversation Cross-Split Leaks:** 0
- **Exact Cross-Split Duplicate Utterances:** 0
- **Near-Duplicate Cross-Split Utterances (RapidFuzz >= 95):** 0
- **Shared Normalized Templates Across Splits (`normalized_utterance`):** 14 *(expected when distinct entities like `chrome` vs `vlc` share `open [APP]`)*
- **Shared Entity Values (`train` ∩ `test`):** 11 entities (backup, chrome, documents, downloads, draft.txt, notepad, notes.txt, project.test.config.json, projects, report.pdf...)
