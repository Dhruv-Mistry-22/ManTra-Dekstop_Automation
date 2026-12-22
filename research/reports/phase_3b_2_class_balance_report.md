# Phase 3B.2 Class Balance Report (`v0.2.0-candidate`)

- **Dataset:** `research/datasets/native_mantra_v2/raw_candidates.jsonl` (`939` records: `train=572`, `dev=183`, `test=184`, `54` distinct `canonical_intent` labels).

## 1. Per-Intent Counts (`train` / `dev` / `test` / `total` / `unique_families` / `unique_templates`)
- **Entity-Rich / High-Variance Intents (`9–11` test examples each):**
  - `open_app`: 33 / 11 / 9 / 53 (23 fam, 27 tmpl)
  - `close_app`: 33 / 11 / 9 / 53 (23 fam, 31 tmpl)
  - `create_file`: 28 / 10 / 11 / 49 (19 fam, 15 tmpl)
  - `create_folder`: 29 / 9 / 10 / 48 (18 fam, 15 tmpl)
  - `delete_file`: 27 / 10 / 10 / 47 (17 fam, 17 tmpl)
  - `open_file_folder`: 28 / 9 / 10 / 47 (17 fam, 17 tmpl)
  - `delete_folder`: 28 / 9 / 9 / 46 (16 fam, 16 tmpl)
  - `list_files`: 28 / 9 / 9 / 46 (16 fam, 20 tmpl)
  - `rename_file`: 27 / 9 / 10 / 46 (16 fam, 16 tmpl)
  - `move_file`: 27 / 9 / 9 / 45 (15 fam, 17 tmpl)
  - `rename_folder`: 27 / 9 / 9 / 45 (15 fam, 15 tmpl)
  - `search_files`: 27 / 9 / 9 / 45 (15 fam, 15 tmpl)
- **Medium-Variance Intents (`3` test examples each):** `ambiguous` (9/3/3/15), `get_active_window` (9/3/3/15), `list_apps` (9/3/3/15), `restart_system` (9/3/3/15), `shutdown_system` (9/3/3/15), `oos` (12/4/4/20).
- **Fixed / Narrow / Unavailable Intents (`2` test examples each):** `copy_text`, `paste_text`, `select_all`, `undo_action`, `redo_action`, `list_desktop`, `list_macros`, `play_macro`, `read_screen`, `record_macro`, `stop_macro`, `undo_last_action`, `multi_step` (6/2/2/10 each); `decrease_volume`, `get_system_info`, `increase_volume`, `insert_predefined_text`, `lock_system`, `logout_user`, `mute_volume`, `sleep_system`, `type_text` (8/2/2/12 each).
- **Negated Subclasses (`36` total across `14` `negated_*` labels):** Evaluated as an aggregated `blocked_negation` safety slice (`0–3` examples per individual subclass).

## 2. Test-Split Sparsity Analysis (`54` Labels Total)
- Classes with `< 5` test examples: **`42 / 54`** (the `12` entity-rich intents have `9–11` test examples each)
- Classes with `< 10` test examples: **`49 / 54`**
- Classes with `< 15` test examples: **`54 / 54`**
- Classes with `< 20` test examples: **`54 / 54`**

## 3. Why 15–20 Test Examples Per Fixed Intent Was Not Forced
For fixed-phrase commands (`"copy"`, `"paste"`, `"select all"`, `"undo"`, `"redo"`, `"list macros"`), generating 75–100 utterances just to reach 15–20 test examples would require superficial word-swapping duplicates. Instead, entity-rich intents were expanded to `9–11` test examples using genuine entity/path diversity, while fixed-phrase intents were expanded to `10–15` distinct phrasings (`2–3` test examples) and must be evaluated via aggregate Macro-F1 / Accuracy rather than per-class claims.
