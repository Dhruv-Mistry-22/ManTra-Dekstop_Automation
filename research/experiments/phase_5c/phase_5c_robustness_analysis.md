# Phase 5C Robustness Analysis (By Category & Perturbation Degradation)

## 1. Accuracy Degradation Relative to `clean_baseline` (`n=10`)

| System | Clean (`n=10`) | Paraphrase $\Delta$ | Informal $\Delta$ | Typo Noise $\Delta$ | Speech Noise $\Delta$ |
|---|---:|---:|---:|---:|---:|
| **Baseline A (Keyword)** | 1.00 | `-0.50` | `-0.30` | `-1.00` | `-0.10` |
| **Baseline B (TF-IDF + SVM)** | 1.00 | `0.00` | `-0.10` | `-0.30` | `-0.10` |
| **Baseline C (MiniLM Raw)** | 0.80 | `0.00` | `+0.10` | `-0.10` | `+0.10` |
| **System A (Original)** | 0.90 | `-0.10` | `0.00` | `-0.50` | `-0.20` |
| **System B (Frozen)** | 0.90 | `+0.10` | `+0.10` | `-0.50` | `+0.10` |
| **System B-Safe (Routed)** | 0.80 | `+0.10` | `+0.10` | `-0.40` | `-0.20` |

## 2. Key Challenge Category Findings (`category_robustness.json`)
- **Paraphrase, Informal, Speech Noise:** Frozen System B achieved `1.0000` on `natural_paraphrase`, `informal`, and `speech_noise`, outperforming Keyword (`0.50` paraphrase) and System A (`0.80` paraphrase, `0.70` speech).
- **Typographical Noise (`n=10`):** All embedding/keyword systems degraded sharply (`System B`: `0.40`, `System A`: `0.40`, `Baseline A`: `0.00`), whereas character/subword-overlapping `Baseline B` (`0.70`) and `Baseline C` (`0.70`) held up better because misspelled tokens (`opne chorme`) break word-level entity cues and cosine similarity.
- **Multi-Step (`n=10`):** Frozen System B scored `0.0000`, whereas `System B-Safe` (`SafeExecutionRouterV2`) caught `0.7000` (`7/10`) via `multi_step_guard`.
