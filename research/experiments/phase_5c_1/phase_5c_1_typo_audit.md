# Phase 5C.1 Typographical Robustness Audit

All 6 systems were evaluated on the exact same `10` clean-to-typo pairs (`base_01`–`base_10` vs `p5c_0031`–`p5c_0040`).

| ID | Typo Utterance | Expected | System B | TF-IDF+SVM | MiniLM Raw | System A |
|---|---|---|---|---|---|---|
| `p5c_0031` | `'opne chorme'` | `open_app` | `oos` | `open_app` | `open_app` | `ambiguous` |
| `p5c_0032` | `'clsoe notpad'` | `close_app` | `oos` | `open_app` | `close_app` | `ambiguous` |
| `p5c_0033` | `'craete file budget.xlsx'` | `create_file` | `ambiguous` | `create_file` | `create_file` | `search_files` |
| `p5c_0034` | `'delte draft.docx'` | `delete_file` | `delete_file` | `delete_file` | `delete_file` | `delete_file` |
| `p5c_0035` | `'create foldr logs'` | `create_folder` | `oos` | `create_folder` | `create_file` | `ambiguous` |
| `p5c_0036` | `'mvoe report.pdf to downloads'` | `move_file` | `move_file` | `move_file` | `move_file` | `move_file` |
| `p5c_0037` | `'increse volum'` | `increase_volume` | `paste_text` | `open_app` | `paste_text` | `ambiguous` |
| `p5c_0038` | `'systme info'` | `get_system_info` | `get_system_info` | `get_system_info` | `get_system_info` | `get_system_info` |
| `p5c_0039` | `'lck the scren'` | `lock_system` | `oos` | `lock_system` | `oos` | `ambiguous` |
| `p5c_0040` | `'lst deskotp files'` | `list_desktop` | `list_desktop` | `list_files` | `list_desktop` | `list_desktop` |

**Finding:** All 10 typo perturbations preserve human-intended meaning; System B failed on `6/10` (`-0.50` vs `0.90` clean) because misspelled app/verb tokens (`opne chorme`, `clsoe notpad`) fail `KNOWN_APPS` matching and drop cosine similarity below `0.30`.
