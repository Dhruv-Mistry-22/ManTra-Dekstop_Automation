# Phase 4.1 Integrity Audit

- **Identical Held-Out Test IDs:** Confirmed all 5 prediction files (`predictions/*.jsonl`) match `test.jsonl`'s `184` `example_id`s in exact order.
- **Dataset & System B Hashes:** Unchanged (`test_phase4_integrity.py` verified SHA-256 checksums against `configs/frozen_environment.json`).
- **Train/Dev/Test Isolation:**
  - Baseline B (`LinearSVC`) fit on `train` (`572`), `C=2.0` selected on `dev` (`183`).
  - Baseline C (`MiniLM Raw`) gallery built from `train` (`572`), OOS threshold `0.25` selected on `dev` (`183`).
  - System B `fit()` received `train` (`572`), `calibrate_oos_threshold()` received `dev` (`183`, selecting `0.30`).
- **Adaptive Learning Isolation:** Inspected `research/experiments/phase_4/logs/sys_b_isolated.db` directly: `SELECT COUNT(*) FROM corrections` returned **`0`** (zero test corrections learned).
- **Memory Reset & Multi-Turn Order:** `run_phase4.py` resets memory whenever `conversation_id` changes and updates memory on `ctx2_*` turn 1 strictly from predicted intent/entity.
