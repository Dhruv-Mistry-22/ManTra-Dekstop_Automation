# Phase 7 Reproducibility Guide

- **Frozen Git Commit:** `869f5f1b8282d63aab0346df16dc4af32179205d` (`git status --short`: `?? research/`)
- **Environment:** Python `3.12.4`, `Windows-11-10.0.26300-SP0`, `Intel64` (12 cores, `15.73` GB RAM), `torch==2.12.1+cpu`, `sentence-transformers==5.6.0` (`all-MiniLM-L6-v2`, `HF_HUB_OFFLINE=1`), `spacy==3.8.14` (`en_core_web_md`), `scikit-learn==1.9.0`, `scipy==1.18.0`, `RapidFuzz==3.14.5`.
- **Random Seeds:** `202601` (`v0.1.0`), `202602` (`v0.2.0`, Phase 4/5B bootstrap), `202603` (Phase 5C), `202604` (Phase 5C.3 pilot), `202606` (Phase 6 bootstrap).
- **Checksums:** `34` dataset, frozen-system, and result SHA-256 hashes recorded in `phase_7_artifact_hash_manifest.json`.

## Exact Reproduction Commands
```powershell
# 1. Native dataset v0.2.0-candidate (939 records)
.\venv\Scripts\python.exe -m research.scripts.expand_native_dataset

# 2. Phase 4 controlled baseline evaluation
.\venv\Scripts\python.exe -m research.experiments.phase_4.run_phase4

# 3. Phase 5B controlled ablation study
.\venv\Scripts\python.exe -m research.experiments.phase_5b.run_phase5b

# 4. Phase 5C robustness challenge & evaluation
.\venv\Scripts\python.exe -m research.experiments.phase_5c.build_challenge_set
.\venv\Scripts\python.exe -m research.experiments.phase_5c.run_phase5c

# 5. Phase 5C.4 public dataset prep & AI pilot annotation
.\venv\Scripts\python.exe -m research.experiments.phase_5c_4.prepare_public_datasets
.\venv\Scripts\python.exe -m research.experiments.phase_5c_4.ai_annotation.generate_ai_annotations

# 6. Phase 6.1 authorized external benchmarks
.\venv\Scripts\python.exe -m research.experiments.phase_6.run_phase6_1

# 7. Complete research verification suite (62 tests)
.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v
```

- **Platform Limitations:** `pynput` and `pytesseract`/Tesseract are unavailable in `venv` (4 macro/OCR intents non-executable); `all-MiniLM-L6-v2` runs CPU-only; Windows `tracemalloc`/wall-clock latencies vary slightly by CPU load.
