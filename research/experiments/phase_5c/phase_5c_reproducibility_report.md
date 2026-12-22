# Phase 5C Reproducibility Report

- **Git Commit:** `869f5f1b8282d63aab0346df16dc4af32179205d`
- **Protected Hashes Snapshot:** `research/experiments/phase_5c/configs/protected_hashes.json` (`18` protected files verified unchanged).
- **Challenge Set:** `robustness_challenge_v1.jsonl` (`124` records, `SEED=202603`, SHA-256 `753ee8144ffc4a661094849b0cc65f3a1b9ed0174761b43e5ac1781d75f948b0`).
- **Reproduction Commands:**
```powershell
.\venv\Scripts\python.exe -m research.experiments.phase_5c.build_challenge_set
.\venv\Scripts\python.exe -m research.experiments.phase_5c.run_phase5c
```
