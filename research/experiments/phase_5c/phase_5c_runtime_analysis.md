# Phase 5C Runtime & Resource Analysis

Measured on `Windows-11-10.0.26300-SP0` (`Intel64`, 12 logical cores, `15.73` GB RAM, Python `3.12.4`, `torch 2.12.1+cpu`) across all `124` challenge utterances (`runtime_metrics.json`):

| System | Cold Start (ms) | Mean (ms) | Median (ms) | P90 (ms) | P95 (ms) | Peak `tracemalloc` (KB) | RSS (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline A (Keyword)** | 0.0002 | 0.0524 | 0.0589 | 0.0668 | 0.0693 | 38.15 | 123.65 |
| **Baseline B (TF-IDF + SVM)** | 28.3163 | 1.3871 | 1.3121 | 1.5957 | 1.6529 | 77.78 | 124.79 |
| **Baseline C (MiniLM Raw)** | 920.1299 | 17.2526 | 17.3688 | 20.5981 | 21.9262 | 213.96 | 456.16 |
| **System A (Original)** | 385.2579 | 90.8679 | 26.1642 | 32.0723 | 32.8615 | 260783.99 | 809.64 |
| **System B (Frozen)** | 283.5741 | 18.7291 | 19.6801 | 23.2301 | 24.6612 | 529.60 | 868.02 |
