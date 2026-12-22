# Phase 5B Reproducibility Report

- **Dataset:** `v0.2.0-candidate` (`train=572`, `dev=183`, `test=184`, `SEED=202602`) — SHA-256 hashes unchanged.
- **Frozen Systems:** System A (`869f5f1`), System B (`research/system_b/`), and System B-Safe (`research/system_b_safe/`) unmodified.
- **Isolated Outputs (`research/experiments/phase_5b/`):**
  - `predictions/B0_*.jsonl` through `B5_*.jsonl`
  - `metrics/ablation_summary.json`, `ablation_slices.json`, `component_tests.json`
  - `statistical_analysis/ablation_stats.json`
  - `latency/ablation_latency.json`
  - `logs/B0_*.db` through `B5_*.db` and `component_adaptive.db` (`data/mantra_v2.db` untouched).
- **Reproduction Command:**
```powershell
.\venv\Scripts\python.exe -m research.experiments.phase_5b.run_phase5b
```
