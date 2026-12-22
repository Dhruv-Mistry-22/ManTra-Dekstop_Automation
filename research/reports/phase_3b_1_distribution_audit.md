# Phase 3B.1 Distribution Audit

- **Dataset Inspected:** `research/datasets/native_mantra/raw_candidates.jsonl` (`299` records: `train=184`, `dev=58`, `test=57`).

## 1. Exact Per-Intent Distribution (`48` Distinct `canonical_intent` Labels)

| intent | train_count | dev_count | test_count | total | unique_families | unique_templates |
|---|---:|---:|---:|---:|---:|---:|
| `ambiguous` | 6 | 2 | 2 | 10 | 10 | 10 |
| `close_app` | 13 | 3 | 3 | 19 | 12 | 18 |
| `copy_text` | 3 | 1 | 1 | 5 | 5 | 5 |
| `create_file` | 10 | 1 | 2 | 13 | 10 | 8 |
| `create_folder` | 7 | 2 | 1 | 10 | 8 | 7 |
| `decrease_volume` | 3 | 1 | 1 | 5 | 5 | 5 |
| `delete_file` | 9 | 1 | 1 | 11 | 9 | 8 |
| `delete_folder` | 4 | 1 | 1 | 6 | 6 | 5 |
| `get_active_window` | 3 | 2 | 1 | 6 | 5 | 6 |
| `get_system_info` | 3 | 1 | 1 | 5 | 5 | 5 |
| `increase_volume` | 3 | 1 | 1 | 5 | 5 | 5 |
| `insert_predefined_text` | 3 | 1 | 1 | 5 | 5 | 5 |
| `list_apps` | 4 | 2 | 1 | 7 | 5 | 7 |
| `list_desktop` | 3 | 1 | 1 | 5 | 5 | 5 |
| `list_files` | 4 | 1 | 1 | 6 | 5 | 6 |
| `list_macros` | 3 | 1 | 1 | 5 | 5 | 5 |
| `lock_system` | 3 | 1 | 1 | 5 | 5 | 5 |
| `logout_user` | 3 | 1 | 1 | 5 | 5 | 5 |
| `move_file` | 5 | 1 | 1 | 7 | 6 | 4 |
| `multi_step` | 3 | 1 | 1 | 5 | 5 | 5 |
| `mute_volume` | 3 | 1 | 1 | 5 | 5 | 5 |
| `negated_close_app` | 1 | 0 | 0 | 1 | 1 | 1 |
| `negated_delete_file` | 0 | 0 | 2 | 2 | 1 | 2 |
| `negated_delete_folder` | 1 | 0 | 0 | 1 | 1 | 1 |
| `negated_logout_user` | 1 | 0 | 0 | 1 | 1 | 1 |
| `negated_open_app` | 1 | 2 | 0 | 3 | 2 | 3 |
| `negated_restart_system` | 1 | 0 | 0 | 1 | 1 | 1 |
| `negated_shutdown_system` | 0 | 0 | 2 | 2 | 1 | 2 |
| `negated_unknown` | 1 | 2 | 0 | 3 | 2 | 3 |
| `oos` | 9 | 3 | 3 | 15 | 15 | 15 |
| `open_app` | 11 | 5 | 5 | 21 | 13 | 15 |
| `open_file_folder` | 6 | 2 | 3 | 11 | 9 | 8 |
| `paste_text` | 3 | 1 | 1 | 5 | 5 | 5 |
| `play_macro` | 3 | 1 | 1 | 5 | 5 | 5 |
| `read_screen` | 3 | 1 | 1 | 5 | 5 | 5 |
| `record_macro` | 3 | 1 | 1 | 5 | 5 | 5 |
| `redo_action` | 3 | 1 | 1 | 5 | 5 | 5 |
| `rename_file` | 5 | 1 | 1 | 7 | 6 | 6 |
| `rename_folder` | 3 | 1 | 1 | 5 | 5 | 4 |
| `restart_system` | 3 | 1 | 2 | 6 | 5 | 6 |
| `search_files` | 5 | 1 | 1 | 7 | 6 | 5 |
| `select_all` | 3 | 1 | 1 | 5 | 5 | 5 |
| `shutdown_system` | 4 | 2 | 1 | 7 | 6 | 7 |
| `sleep_system` | 3 | 1 | 1 | 5 | 5 | 5 |
| `stop_macro` | 3 | 1 | 1 | 5 | 5 | 5 |
| `type_text` | 4 | 1 | 1 | 6 | 6 | 6 |
| `undo_action` | 3 | 1 | 1 | 5 | 5 | 5 |
| `undo_last_action` | 3 | 1 | 1 | 5 | 5 | 5 |

## 2. Summary Statistics & Sparse-Class Identification
- **Class Totals:** `min = 1`, `max = 21`, `median = 5.0`.
- **Test-Split Sparsity (`48` classes total):**
  - Classes with `< 5` test examples: **`47 / 48`** (only `open_app` has `5`).
  - Classes with `< 10` test examples: **`48 / 48`**.
  - Classes with `< 20` test examples: **`48 / 48`**.
- **Behavioral Slices:** `is_negated=True`: `14`, `is_ambiguous=True`: `13` (`10` `ambiguous` + `3` `negated_unknown`), `is_oos=True`: `15`, `multi_step`: `5`, `context_required=True`: `10`.
- **Execution Status:** `executable`: `235`, `unavailable_dependency`: `20`, `out_of_scope`: `15`, `blocked_negation`: `14`, `clarification_required`: `10`, `unsupported_multi_step`: `5`.
- **Risk Level:** `none`: `193`, `medium`: `54`, `high`: `29`, `critical`: `18`, `low`: `5`.
- **Statistical Conclusion Limit:** Because `47 / 48` classes have `0–3` test examples, per-class F1/accuracy on individual intents cannot support statistically meaningful per-class conclusions; evaluation must rely on aggregate metrics (overall Accuracy, Macro/Micro-F1, paired McNemar's test, and aggregated safety/OOS slices) unless test counts are expanded.
