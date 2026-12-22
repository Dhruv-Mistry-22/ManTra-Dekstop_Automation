# Public NLU Dataset Compatibility & Licensing Report

> **Strict Separation:** Public NLU benchmarks evaluate general zero-shot/few-shot intent classification and OOS rejection only. They do **not** prove Windows desktop execution, entity normalization over local paths, or destructive safety.

## 1. Dataset Comparison

| Dataset | Official Source | License & Redistribution | Original Task | Label Structure | Approximate Size | Splits |
|---|---|---|---|---|---|---|
| **CLINC150** | `clinc/oos-eval` (HF: `clinc_oos`, `plus`) | **CC BY 3.0** (attribution required; prefer external download via script) | Multi-domain intent classification + OOS detection | 150 in-scope intents across 10 domains + `oos` (151 classes) | 23,700 utterances (`plus`) | `train`, `validation`, `test` |
| **HWU64** | `xliuhw/NLU-Evaluation-Data` (GitHub / HF) | **CC BY 4.0** (attribution required) | Home/personal assistant NLU | 64 intents across 18 scenarios (`scenario_intent`) | ~25,716 utterances | `train`, `test` (or K-fold) |
| **BANKING77** | `PolyAI-LDN/task-specific-datasets` (HF: `banking77`) | **CC BY 4.0** (attribution required) | Fine-grained single-domain banking intent classification | 77 fine-grained banking intents | 13,083 utterances | `train` (10,003), `test` (3,080) |
| **SLURP** | `pswietojanski/slurp` (GitHub / HF) | **CC BY 4.0** (attribution required) | Spoken language understanding (in-home robot/assistant) | `(scenario, action)` intent + slot spans | ~72,277 utterances | `train`, `devel`, `test` |

## 2. Compatibility & Required Label Mapping
- **No Mapping to ManTra's 37 Intents:** Original dataset labels are preserved verbatim (`original_label`, `is_oos`) in `research/datasets/schemas/public_nlu_schema.json`.
- **CLINC150** directly tests OOS rejection (`is_oos = (label == "oos")`).
- **HWU64 & SLURP** test multi-scenario assistant intent discrimination (closest in domain to personal assistant commands, though lacking Windows filesystem/process/negation-safety semantics).
- **BANKING77** tests fine-grained semantic discrimination among closely related intents using `all-MiniLM-L6-v2` vs TF-IDF baselines.

## 3. Known Limitations
1. None of CLINC150, HWU64, BANKING77, or SLURP include Windows OS control, multi-dot file paths, destructive-action confirmation, or single-pass negation safety.
2. HuggingFace `datasets` package is not installed in the production `venv` (listed in `research/requirements-research.txt`).
