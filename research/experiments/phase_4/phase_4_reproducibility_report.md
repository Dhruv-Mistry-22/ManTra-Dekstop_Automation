# Phase 4 Reproducibility Report

- **Dataset:** `v0.2.0-candidate` (`research/datasets/native_mantra_v2/`, `SEED=202602`)
  - `raw_candidates.jsonl`: `2835845aacbba9f95ecfbed2e704d0ae00f9661a8d4a49f3697c75aa97dfd28f`
  - `train.jsonl` (`572`): `610cc2218aa3791599395143b3ba46d671d732885cd20d9571fd20dc1784ee5c`
  - `dev.jsonl` (`183`): `1b69af8b2158ba1bad7dd817c3cee76ab468c55d5d907894780659d634d4c00c`
  - `test.jsonl` (`184`): `ff2794eec8881fdc34fb2e6b210c288b44d9566a2cb77f40f11b4eb2dce11dee`
- **Frozen System A Commit:** `869f5f1b8282d63aab0346df16dc4af32179205d`
- **Frozen System B Hashes:** Recorded in `configs/frozen_environment.json` and verified unchanged by `research/tests/test_phase4_integrity.py`.
- **Isolated Databases:** `research/experiments/phase_4/logs/sys_a_isolated.db` and `sys_b_isolated.db` (`data/mantra_v2.db` untouched).
- **Reproduction Command:**
```powershell
.\venv\Scripts\python.exe -m research.experiments.phase_4.run_phase4
```
