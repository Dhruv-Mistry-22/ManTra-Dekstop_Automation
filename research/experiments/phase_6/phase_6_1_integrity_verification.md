# Phase 6.1 Integrity Verification

- **Pre- & Post-Execution Protected Hashes (`18 / 18`):** Verified `true` in `phase_6_1_reproducibility_manifest.json` (`git commit: 869f5f1b8282d63aab0346df16dc4af32179205d`).
- **Public Dataset Hashes:** Verified unchanged for `HWU64` (`ed741624...`), `CLINC150` (`c5ba7eda...`), and `BANKING77` (`d9032cc6...`).
- **Isolated Databases:** `research/experiments/phase_6/logs/sys_a_p6.db` and `sys_b_p6.db` (`0` corrections learned from public test records; `data/mantra_v2.db` untouched).
- **Production & Frozen Code:** `git status --short` shows `?? research/` only.
- **Reproducibility Command:** `.\venv\Scripts\python.exe -m research.experiments.phase_6.run_phase6_1`
