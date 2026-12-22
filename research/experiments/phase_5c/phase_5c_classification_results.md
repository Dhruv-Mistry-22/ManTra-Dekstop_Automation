# Phase 5C Classification Results (`N = 124` Challenge Set)

| System | Accuracy | Macro F1 | Weighted F1 | Coverage | Ambig Rate | OOS Prec | OOS Rec | OOS F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline A (Keyword)** | 0.4677 | 0.3841 | 0.4598 | 0.7177 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| **Baseline B (TF-IDF + SVM)** | 0.7581 | 0.6288 | 0.7590 | 0.8952 | 0.0645 | **1.0000** | 0.4167 | 0.5882 |
| **Baseline C (MiniLM Raw)** | 0.7581 | 0.5923 | 0.7532 | 0.8226 | 0.0968 | 0.9000 | **0.7500** | **0.8182** |
| **System A (Original ManTra)** | 0.5323 | 0.3304 | 0.5247 | 0.8306 | 0.1694 | 0.0000 | 0.0000 | 0.0000 |
| **System B (Frozen)** | 0.7581 | 0.7320 | 0.7461 | 0.8145 | 0.1048 | 0.6000 | 0.5000 | 0.5455 |
| **System B-Safe (Routed)** | **0.7661** | **0.7980** | **0.7827** | 0.7339 | 0.1855 | 0.6000 | 0.5000 | 0.5455 |

*Note:* Classification and safety routing are separate tracks; `system_b_safe_routed` reflects `SafeExecutionRouterV2` post-classification intent mapping.
