# Phase 4 Latency & Resource Measurements

Timing measured with `time.perf_counter()` across all `184` warm test utterances; cold-start measured separately from per-utterance inference.

| System | Cold Start / Fit (ms) | Mean (ms) | Median (ms) | P90 (ms) | P95 (ms) | P99 (ms) | Peak `tracemalloc` (KB) | Process RSS (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline A (Keyword)** | 0.0003 | 0.0645 | 0.0579 | 0.1193 | 0.1283 | 0.1477 | 56.62 | 123.30 |
| **Baseline B (TF-IDF + SVM)** | 171.2468 | 1.9948 | 2.0439 | 2.6179 | 2.8677 | 3.4029 | 96.70 | 125.12 |
| **Baseline C (MiniLM Raw)** | 1289.6075 | 22.5258 | 23.2515 | 27.1016 | 27.9915 | 30.4362 | 310.54 | 458.85 |
| **System A (Original)** | 474.6126 | 104.2323 | 44.2688 | 55.4486 | 59.7088 | 95.4645 | 260729.07 | 814.06 |
| **System B (Candidate)** | 11758.3444 *(incl. dev cal)* | 24.0090 | 24.5961 | 27.1107 | 28.4123 | 32.5590 | 431.75 | 869.76 |

*Note:* System A loads `en_core_web_md` inside `process_command()` on the first test utterance (explaining higher `mean_ms=104.23` and `260 MB` `tracemalloc` peak vs `median_ms=44.27`), whereas System B avoids spaCy entirely (`median_ms=24.60`).
