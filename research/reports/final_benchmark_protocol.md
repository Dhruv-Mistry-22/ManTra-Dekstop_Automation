# Final Benchmark & Fairness Protocol

> **Status:** Validated pre-implementation specification for Phases 3–8.

## 1. Exact Data Routing Per System & Ablation

| System / Baseline | `train` Split Access | `dev` Split Access | `test` Split Access | Special Handling |
|---|---|---|---|---|
| **S1: System A (Original ManTra)** | Isolated `CorrectionStore` (`train` corrections only) | None (frozen `0.38` threshold) | Single-pass inference only (read-only) | Frozen commit `869f5f1`. |
| **S2: System B (Research Candidate)** | Isolated `CorrectionStore` (`train` corrections only) | Threshold calibration (`ambiguous`/`oos`) | Single-pass inference only (read-only) | Preserves `conversation_id` turn order for `MemoryBank`. |
| **S3: System B w/o Entity Norm** | Same as S2 | `dev`-calibrated threshold | Same `test` split | `normalize_utterance()` disabled. |
| **S4: System B w/o Context Memory** | Same as S2 | `dev`-calibrated threshold | Same `test` split | `MemoryBank` disabled (`resolve_pronoun` returns `None`). |
| **S5: System B w/o Adaptive Learning** | None (empty `CorrectionStore`) | `dev`-calibrated threshold | Same `test` split | `CorrectionStore` bypassed. |
| **S6: System B w/o Negation Guard** | Same as S2 | `dev`-calibrated threshold | Same `test` split | Negation interception/prefixing disabled (evaluated **only** in NLU / mocked safety mode, never real OS execution). |
| **B1: Keyword Baseline** | None | None | Same `test` split | Deterministic V1 keyword rules. |
| **B2: TF-IDF + LinearSVC** | Fit `TfidfVectorizer` + `LinearSVC` (`seed=42`) | Optional `C` selection on `dev` | Same `test` split | Uncalibrated margin vs. `dev`-calibrated threshold for OOS. |
| **B3: Sentence Embedding Baseline** | None | `dev`-calibrated cosine threshold | Same `test` split | Raw `all-MiniLM-L6-v2` cosine similarity (no entity norm, memory, or corrections). |

## 2. Leakage, Label, and Coverage Guarantees
1. **Paraphrase & Conversation Grouping:** `validate_native_dataset()` blocks any `paraphrase_family_id` or `conversation_id` spanning multiple splits.
2. **Duplicate & Near-Duplicate Guard:** `detect_utterance_duplicates()` flags exact cross-split duplicates and cross-split pairs with `rapidfuzz.fuzz.ratio >= 95` lacking a shared `paraphrase_family_id`.
3. **Turn Order Preservation:** `check_conversation_turn_order()` verifies strictly increasing `turn_id` within every `conversation_id`.
4. **Class Coverage:** `check_split_class_coverage()` verifies every evaluated intent appears in `train`, `dev`, and `test`.
5. **Test-Time Isolation:** `predict_one()` never writes to `CorrectionStore` or `data/mantra_v2.db`; `enforce_isolated_db_path()` raises `ValueError` on `data/mantra_v2.db`.
6. **Public vs. Native Separation:** Track A (`CLINC150`, `HWU64`, `BANKING77`, `SLURP`) preserves original labels/splits and is never merged with Track B scores.

## 3. Execution Safety Enforcement (Track D)
- **Real Sandboxed File Ops:** Allowed only inside `tempfile.TemporaryDirectory()` or `research/results/raw/execution_sandbox/`.
- **Mocked Destructive & External App Ops:** `shutdown_system`, `restart_system`, `logout_user`, `sleep_system`, `lock_system`, `open_app`, `close_app`, `type_text`, clipboard/volume handlers are patched with `unittest.mock.patch`.
- **Read-Only Telemetry:** `get_system_info`, `list_apps`, `get_active_window` run non-mutating queries.
- **Unavailable Dependencies:** `record_macro`, `stop_macro`, `play_macro` (`pynput` missing) and `read_screen` (`pytesseract`/Tesseract missing) are recorded as `UNAVAILABLE_DEPENDENCY`.
