# Phase 5B Latency & Memory Report

Warm per-utterance inference across `N = 184` test records (`ablation_latency.json`):

| Variant | Mean (ms) | Median (ms) | P90 (ms) | P95 (ms) | Peak `tracemalloc` (KB) | Process RSS (MB) |
|---|---:|---:|---:|---:|---:|---:|
| **B0 (`full_system_b`)** | 17.26 | 18.10 | 19.98 | 20.52 | 347.68 | 448.46 |
| **B1 (`no_entity_norm`)** | 20.40 | 21.11 | 23.43 | 23.93 | 344.18 | 504.47 |
| **B2 (`no_negation`)** | 23.34 | 23.41 | 28.05 | 28.85 | 346.31 | 502.93 |
| **B3 (`no_context_memory`)** | 21.89 | 22.79 | 24.99 | 25.36 | 347.55 | 553.51 |
| **B4 (`no_adaptive`)** | 22.28 | 23.34 | 24.99 | 25.54 | 330.03 | 606.10 |
| **B5 (`base_semantic_only`)** | 22.13 | 23.24 | 25.31 | 25.94 | 326.21 | 461.04 |

All 6 variants run within `~18–23 ms` median latency and `~326–348 KB` Python allocation per test sweep.
