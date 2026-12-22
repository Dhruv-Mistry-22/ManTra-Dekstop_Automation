# Phase 3A.1 Risk Register

| Risk ID | Severity | Component | Description | Mitigation Required Before Phase 3B |
|---|---|---|---|---|
| **R-01** | **Medium** | `entities.py` | Overlapping entity match: filenames like `notes.txt` also trigger `FOLDER_NAMES` (`folder='notes'`), and `.tar.gz` triggers `folder='archive'`. | Fix `extract_entities()` to strip/exclude matched file spans before folder matching and support multi-dot extensions. |
| **R-02** | **Medium** | `entities.py` | Common words (`notes`, `work`) in `FOLDER_NAMES` are replaced with `[FOLDER]` in non-folder sentences (`"my work on notes is done"`). | Require folder-context cues or avoid normalizing bare `FOLDER_NAMES` outside file/folder contexts, or document as known limitation. |
| **R-03** | **Low** | `negation.py` | Standalone `"not"` returns `is_negated=False`. | Add `"not"` to `_STANDALONE_CANCEL_WORDS` or negation check + unit test. |
| **R-04** | **Low** | `memory.py` | Multi-type context (`app` + `file` both in `MemoryBank`) resolves bare `"it"` to most recent entry rather than flagging ambiguity. | Document policy explicitly or restrict bare `"it"` when conflicting entity types exist. |
| **R-05** | **Low** | `research/tests/system_b/` | Missing unit tests for `calibrate_oos_threshold()`, cold/warm determinism, cross-instance memory isolation, and `mock.assert_not_called()` router proof. | Add unit tests before dataset benchmarking. |
