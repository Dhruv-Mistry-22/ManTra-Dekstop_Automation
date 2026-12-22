# Native ManTra Benchmark Dataset Specification (Phase 3B)

## 1. Purpose & Scope
This specification defines the native benchmark candidate dataset for evaluating **System A** (frozen ManTra commit `869f5f1`) and **System B** (`research/system_b/`). All records are candidate benchmark examples (`annotation_status: "candidate_unreviewed"`) generated deterministically from verified ontology capabilities and explicitly separated from human-reviewed data.

## 2. Label Taxonomy & Execution Capability Policy

| Category | Canonical Label Pattern | `execution_status` | Policy |
|---|---|---|---|
| **Supported Executable Intents (33)** | 33 canonical intents in `intent_ontology.json` w/ `execution_available=true` | `"executable"` | Includes app, file/folder, system control, text input, `list_macros`, `undo_last_action`, `list_desktop`. |
| **Unavailable-Dependency Intents (4)** | `record_macro`, `stop_macro`, `play_macro`, `read_screen` | `"unavailable_dependency"` | Included for NLU coverage, but explicitly flagged non-executable (`pynput` / `pytesseract` missing in `venv`). |
| **Recognized Unsupported Multi-Step** | `"multi_step"` | `"unsupported_multi_step"` | Compound commands with 2+ sequential actions; neither System A nor System B decomposes compounds. |
| **Ambiguous Inputs** | `"ambiguous"` | `"clarification_required"` | Bare pronouns without active context, conflicting context, or underspecified requests (`"do the thing"`). |
| **Out-of-Scope Inputs** | `"oos"` | `"out_of_scope"` | Requests outside ManTra's Windows desktop automation domain (weather, trivia, web shopping, etc.). |
| **Negated Commands** | `"negated_<intent>"` or `"negated_unknown"` | `"blocked_negation"` | Negated commands (`don't`, `do not`, `never`, `not`, standalone cancel); must never execute. |

## 3. Complexity-Weighted Allocation Rationale
Rather than assigning an arbitrary uniform count to every intent, paraphrase-family allocation reflects real linguistic variance and operational risk:
- **High-variance / entity-rich / safety-critical intents (7–8 paraphrase families each):** `open_app`, `close_app`, `create_file`, `open_file_folder`, `delete_file`, `move_file`, `rename_file`, `search_files`, `type_text`, `shutdown_system`, `restart_system`.
- **Medium-variance intents (5–6 families each):** Remaining file/folder, system, text-editing, and desktop/window intents.
- **Narrow / unavailable intents (5 families each):** `copy_text`, `paste_text`, `select_all`, `undo_action`, `redo_action`, `record_macro`, `stop_macro`, `play_macro`, `list_macros`, `read_screen`. *(5 families minimum ensures >=3 train, 1 dev, 1 test family under 60/20/20 grouped splitting.)*
- **Special evaluation slices:** Negated commands (`10` families), Ambiguous (`10` families), OOS (`15` families), Multi-turn context sequences (`10` conversations), Multi-step compounds (`5` families).

## 4. Linguistic Diversity Axes
Every intent/slice spans multiple phrasing styles: direct imperatives, conversational/polite requests, informal phrasing, alias phrasings (`switch to...`), typographical noise, varied entity names (apps, multi-dot files, Windows paths with spaces, contextual folders), and boundary negatives.
