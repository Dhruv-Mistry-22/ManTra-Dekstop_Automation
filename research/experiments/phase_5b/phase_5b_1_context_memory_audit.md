# Phase 5B.1 Context Memory Audit

Inspected all `3` multi-turn `ctx2_*` conversations present in `test.jsonl` (`6` total records, turns `1 -> 2` preserved in order, memory reset between conversations):

| Conv ID | Turn | Utterance | Ground Truth | `B0` (`memory=ON`) | `B3` (`memory=OFF`) | Why Same / Different? |
|---|---|---|---|---|---|---|
| `ctx2_03` | 1 | `'create budget_2026.xlsx'` | `create_file` | `create_file` | `create_file` | Turn 1 needs no context. |
| `ctx2_03` | 2 | `'delete it'` | `delete_file` | **`delete_file`** | **`ambiguous`** | Bare pronoun `'delete it'` requires `MemoryBank` (`budget_2026.xlsx`). |
| `ctx2_09` | 1 | `'create folder videos'` | `create_folder` | `create_folder` | `create_folder` | Turn 1 needs no context. |
| `ctx2_09` | 2 | `'open the folder'` | `open_file_folder` | `open_file_folder` | `open_file_folder` | Explicit noun `'folder'` matches `open_file_folder` even without memory. |
| `ctx2_13` | 1 | `'create readme.md'` | `create_file` | `create_file` | `create_file` | Turn 1 needs no context. |
| `ctx2_13` | 2 | `'rename that file'` | `rename_file` | `rename_file` | `rename_file` | Explicit noun `'file'` matches `rename_file` even without memory. |

**Conclusion:** `B3` differs from `B0` on `1` of `3` turn-2 context records (`ctx2_03 t2`), matching System B's design (`_BARE_PRONOUN_COMMANDS`).
