# ManTra Research Benchmarking Framework

Isolated, reproducible benchmarking and experimental evaluation infrastructure for **ManTra — Offline Desktop Intelligence**.

> **Status:** Phase 2 (Benchmark Infrastructure) complete. No synthetic datasets have been generated, no public datasets have been downloaded, and no experimental benchmarks have been executed yet.

## Isolation & Non-Contamination Rules

1. **Zero Production Edits:** Production modules (`core/`, `modules/`, `gui/`, `main.py`, `mantra.py`) and `requirements.txt` are never modified to inflate benchmark scores.
2. **Database Isolation:** Production SQLite storage (`data/mantra_v2.db`) is never read or written by benchmark scripts. All adaptive learning and memory experiments must use isolated temporary or `research/`-scoped SQLite files.
3. **Strict Split Hygiene:** Paraphrase families (`paraphrase_family_id`) are grouped so related paraphrases never span `train`/`dev`/`test`. Adaptive learning (`CorrectionStore`) and threshold tuning are strictly restricted to `train`/`dev` splits.
4. **No Fabricated Results:** `results/raw/`, `results/processed/`, `results/figures/`, and `results/tables/` remain empty until genuine experiments are run.

## Directory Layout

- `configs/` — Frozen random seeds, split rules, and experiment configuration (`experiment_config.yaml`, `random_seeds.yaml`, `split_config.yaml`).
- `datasets/` — Schemas (`schemas/`), provenance docs (`README.md`), and placeholders for `public/`, `native/`, and `manifests/`.
- `baselines/` — Unified evaluator interfaces for all 6 baselines + full ManTra pipeline + component ablations.
- `tracks/` — Track scaffolds (`public_nlu/`, `native_nlu/`, `ablation/`, `execution/`, `robustness/`).
- `metrics/` — Configuration, leakage validation, and raw-result serialization utilities.
- `scripts/` — Entrypoints for validation and future experiment runs.
- `results/` — Output directories (`raw/`, `processed/`, `figures/`, `tables/`).
- `reports/` — Verified `intent_ontology.json`, Phase 2.1 audit reports (`intent_reconciliation.csv`, `implementation_discrepancies.md`, `prediction_execution_trace.md`, `negation_audit.md`, `threshold_audit.md`, `baseline_implementation_audit.md`, `dataset_leakage_audit.md`), and Phase 2.2 design/closure specs (`runtime_trace_failure_analysis.md`, `system_a_frozen_specification.md`, `system_b_candidate_design.md`, `comparison_protocol.md`, `execution_safety_protocol.md`).
- `tests/` — Infrastructure unit tests using clearly labeled test fixtures only.

## Running Infrastructure Tests

```powershell
.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v
```
