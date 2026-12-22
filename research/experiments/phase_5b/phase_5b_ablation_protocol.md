# Phase 5B Ablation Protocol

- **Secondary Analysis Notice:** Evaluates on the previously inspected `v0.2.0-candidate` held-out `test` split (`N = 184`), not a new independent test set.
- **Frozen Systems Preserved:** Production ManTra, System A (`869f5f1`), frozen System B (`research/system_b/`), and System B-Safe (`research/system_b_safe/`) remain completely unmodified.
- **Controlled Configuration:** All 6 variants (`B0`–`B5`) instantiate `SystemBClassifier` via boolean flags (`use_entity_normalization`, `use_negation_guard`, `use_context_memory`, `use_adaptive_learning`) with `train` (`572`) fitting, `dev` (`183`) OOS threshold calibration (`0.30`), isolated SQLite DBs, per-conversation memory resets, and read-only `test` (`184`) inference.
- **Runner:** `.\venv\Scripts\python.exe -m research.experiments.phase_5b.run_phase5b`.
