# Phase 6.0.1 Track C Methodology Review

- **Audit Question:** Does Track C (`Track_C1`, `Track_C2`, `Track_C3`) genuinely measure **cross-domain robustness**?
- **Finding:** **NO.** Every Track C experiment trains and evaluates within the **same** dataset and domain:

| Sub-Track | Train Dataset & Split | Eval Dataset & Split | Shared Ontology? | Independent Domains? | Actual Phenomenon Measured |
|---|---|---|---|---|---|
| `Track_C1` | `CLINC150` `train` (`15,100`) | `CLINC150` `test` (`5,500`) | Same 151 labels | **No** (same dataset) | **In-domain external NLU benchmark** |
| `Track_C2` | `HWU64` `train` (`9,960`) | `HWU64` `test` (`1,076`) | Same 64 labels | **No** (same dataset) | **In-domain external NLU benchmark** |
| `Track_C3` | `BANKING77` `train` (`10,003`) | `BANKING77` `test` (`3,080`) | Same 77 labels | **No** (same dataset) | **In-domain external NLU benchmark** |

## Recommendation
- **Do NOT label Track C as "Cross-Domain Robustness."** Rename Track C to **"Track C — In-Domain External NLU Benchmarks (Representation Comparison)"** so the paper accurately states it benchmarks `TF-IDF + LinearSVC` vs. `all-MiniLM-L6-v2` on independent public NLU datasets.
- Genuine cross-domain evidence for ManTra comes from **Track A** (`HWU64` volume transfer, `N=36`) and **Track B** (cross-domain OOS rejection on `BANKING77`, `CLINC150`, and `HWU64`).
