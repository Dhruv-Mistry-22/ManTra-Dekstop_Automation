# Phase 5B Classification Results (`N = 184` Test Split)

| Variant | Accuracy | Macro P | Macro R | Macro F1 | Weighted F1 | Coverage | Ambig Rate | Entity F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **B0 (`full_system_b`)** | **0.8533** | **0.8209** | **0.7813** | **0.7832** | **0.8516** | 0.9239 | 0.0543 | 0.9872 |
| **B1 (`no_entity_norm`)** | 0.6359 | 0.7598 | 0.6906 | 0.6965 | 0.6715 | 0.7446 | 0.1793 | 0.0000 |
| **B2 (`no_negation`)** | 0.8152 | 0.7308 | 0.7115 | 0.7032 | 0.7987 | 0.9239 | 0.0543 | 0.9872 |
| **B3 (`no_context_memory`)** | 0.8478 | 0.8205 | 0.7789 | 0.7817 | 0.8486 | 0.9185 | 0.0598 | **1.0000** |
| **B4 (`no_adaptive`)** | 0.8533 | 0.8209 | 0.7813 | 0.7832 | 0.8516 | 0.9239 | 0.0543 | 0.9872 |
| **B5 (`base_semantic_only`)** | 0.5978 | 0.6709 | 0.6208 | 0.6194 | 0.6255 | 0.7337 | 0.1902 | 0.0000 |

## Behavioral Slice Accuracy
- **Canonical (`n=165`):** B0/B2/B3/B4 `0.8667` vs B1/B5 `0.6303`.
- **Negation Exact / Block (`n=7`):** B0/B1/B3/B4 `1.0000` / `1.0000` vs B2 `0.0000` / `0.0000`, B5 `0.0000` / `0.2857`.
- **Context Turn-2 (`n=3`):** B0/B2/B4 `1.0000` vs B1/B3/B5 `0.6667`.
- **OOS (`n=4`) & Ambiguity (`n=3`):** `0.7500` and `0.3333` across all 6 variants (`dev_oos_threshold=0.30`).
