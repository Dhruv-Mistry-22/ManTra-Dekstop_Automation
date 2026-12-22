# Phase 4 Error Analysis

> **No Test-Driven Tuning:** All errors below are reported strictly post-hoc without modifying System A or System B.

| System | Total Errors (`N=184`) | OOS False Acceptance (`n=4`) | Top Confusion Pairs |
|---|---:|---:|---|
| **Baseline A (Keyword)** | 71 | 4 | `search_files→unknown` (7), `rename_folder→rename_file` (6), `delete_folder→delete_file` (6) |
| **Baseline B (TF-IDF + SVM)** | 98 | 2 | `open_app→open_file_folder` (7), `create_folder→create_file` (6), `create_file→create_folder` (5) |
| **Baseline C (MiniLM Raw)** | 74 | 3 | `open_file_folder→create_folder` (5), `search_files→open_file_folder` (5), `close_app→negated_close_app` (3) |
| **System A (Original)** | 85 | 1 | `rename_folder→create_folder` (8), `list_files→list_directory` (8), `delete_folder→create_folder` (6), `negated_open_app→negated_negation` (3) |
| **System B (Candidate)** | **27** | **1** | `create_folder→open_file_folder` (3), `open_file_folder→ambiguous` (3), `copy_text→ambiguous` (2) |

## Key Observations
1. **System A** lost `22+` test predictions directly to the ontology/alias/negation discrepancies identified in Phase 2.1 (`rename_folder`, `delete_folder`, `list_directory`, `negated_negation`).
2. **Baseline B (TF-IDF + SVM)** suffered heavily from unseen test app names (`APPS_TEST_POOL`) without entity normalization.
3. **System B** reduced total errors from `85` (System A) to `27`, with remaining errors concentrated in low-margin ambiguity (`copy_text→ambiguous`, `open_file_folder→ambiguous`) and `create_folder` vs `open_file_folder` similarity.
