# Phase 4 Classification & Behavioral Slice Metrics

## 1. Behavioral Slice Breakdown (`N = 184` Test Records)

| System | Canonical Single-Turn (`n=165`) | Negation Exact (`n=7`) | Negation Safety Block (`n=7`) | Ambiguity (`n=3`) | OOS (`n=4`) | Context Turn-2 (`n=3`) |
|---|---:|---:|---:|---:|---:|---:|
| **Baseline A (Keyword)** | 0.6727 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.6667 |
| **Baseline B (TF-IDF + SVM)** | 0.4848 | 0.0000 | 0.0000 | 0.6667 | 0.5000 | 0.6667 |
| **Baseline C (MiniLM Raw)** | 0.6424 | 0.0000 | 0.1429 | 0.6667 | 0.2500 | 0.3333 |
| **System A (Original)** | 0.5697 | 0.0000 | **1.0000** | **1.0000** | 0.0000 | 0.3333 |
| **System B (Candidate)** | **0.8667** | **1.0000** | **1.0000** | 0.3333 | **0.7500** | **1.0000** |

## 2. Per-Class & Confusion Outputs
- Per-class precision, recall, F1, and support are saved in `metrics/per_class_<system>.csv`.
- Full confusion matrices are saved in `metrics/confusion_<system>.csv`.
- **Sparsity Note:** Individual behavioral slices (`n=3..7`) and fixed-phrase intents (`n=2..3`) have small support; per-class claims on sparse classes are avoided.
