# Fair Comparison & Experimental Protocol

> **Rule:** All systems are evaluated on the **identical held-out `test` split** under offline (`HF_HUB_OFFLINE=1`, `local_files_only=True`) conditions. Neither `CorrectionStore` nor threshold calibration may access `test`.

## 1. Systems Under Comparison

| ID | System | Training / Fitting (`train` only) | Threshold / Calibration (`dev` only) | Notes |
|---|---|---|---|---|
| **S1** | **System A (Original ManTra)** | `CorrectionStore` populated from `train` corrections in isolated DB | Frozen production (`0.38` cosine, `85` fuzzy, `freq>=2`) | Frozen commit `869f5f1`. |
| **S2** | **System B (Research Candidate)** | `CorrectionStore` populated from `train` corrections in isolated DB | Calibrated on `dev` split only | Implements unified 37-intent ontology & single negation pass. |
| **S3** | **System B w/o Entity Normalization** | Same as S2 | Calibrated on `dev` | Ablation: disables `normalize_utterance()` placeholders. |
| **S4** | **System B w/o Contextual Memory** | Same as S2 | Calibrated on `dev` | Ablation: disables `MemoryBank` pronoun resolution. |
| **S5** | **System B w/o Adaptive Learning** | None (empty `CorrectionStore`) | Calibrated on `dev` | Ablation: disables `CorrectionStore` override. |
| **S6** | **System B w/o Negation Guard** | Same as S2 | Calibrated on `dev` | Ablation: disables negation interception/prefixing. |
| **B1** | **Keyword Baseline** | None | None | Wraps V1 keyword rules (`_keyword_fallback` / `_V1_RULES`). |
| **B2** | **TF-IDF + LinearSVC** | Fit on `train` split only (`seed=42`) | Optional `C` / margin check on `dev` | Independent `sklearn` linear baseline. |
| **B3** | **Sentence Embedding Baseline** | None (zero-shot `all-MiniLM-L6-v2`) | Cosine threshold on `dev` | Pure `all-MiniLM-L6-v2` without entity normalization, memory, or corrections. |

## 2. Controlled Comparison Rules
1. **Identical Test Inputs:** Every system receives the exact same ordered `test` split (preserving `conversation_id` turn order for context-aware systems; single-turn systems receive the same utterances).
2. **Leakage Prevention:** `paraphrase_family_id` and `conversation_id` never cross `train`/`dev`/`test` boundaries (`validate_native_dataset`).
3. **Separate Public vs. Native Reporting:** Track A (`CLINC150`, `HWU64`, `BANKING77`, `SLURP`) and Track B (Native ManTra) metrics are never averaged or combined.
4. **Statistical Testing:** Report Accuracy, Macro-F1, Weighted-F1, 95% bootstrap confidence intervals (`1000` resamples, `seed=202602`), and paired McNemar's test (`scipy.stats`) on held-out `test` predictions.
