# Phase 4 Experimental Protocol

- **Dataset:** `v0.2.0-candidate` (`research/datasets/native_mantra_v2/`): `train=572`, `dev=183`, `test=184` (`939` total).
- **Frozen System A:** Commit `869f5f1b8282d63aab0346df16dc4af32179205d` (`modules/intent_module.py`, `modules/entity_aware_intent.py`, `modules/nlp_module.py`).
- **Frozen System B:** `research/system_b/` (verified SHA-256 hashes in `configs/frozen_environment.json`).
- **Environment:** Python `3.12.4`, `Windows-11-10.0.26300-SP0`, `Intel64` (12 logical cores, `15.73` GB RAM), `torch==2.12.1+cpu`, `scikit-learn==1.9.0`, `scipy==1.18.0`, `sentence-transformers==5.6.0`, `spacy==3.8.14`.
- **Anti-Leakage Controls:** `train` used strictly for fitting; `dev` used strictly for `LinearSVC` `C` selection (`2.0`), Baseline C OOS threshold (`0.25`), and System B OOS threshold (`0.30`); `test` (`184` records) strictly read-only. Memory reset before every independent test case and updated only from Turn-1 predictions on `ctx2_*` conversations.
- **Runner:** `.\venv\Scripts\python.exe -m research.experiments.phase_4.run_phase4`.
