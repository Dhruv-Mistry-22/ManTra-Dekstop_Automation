# ManTra — Offline Desktop Intelligence (Research Release)

> **Branch:** `research-release` (orphan branch; independent of `main`)  
> **Frozen Production Reference (System A):** Git commit `869f5f1b8282d63aab0346df16dc4af32179205d` (`main`)  
> **Validation Verdict:** **CONDITIONAL PASS** (Phase 7.0 Final Research Validation)

---

## Important Scientific & Scope Warnings

Before interpreting any benchmark score in this repository, note the following verified boundaries:

- **Native dataset is `candidate_unreviewed`:** All `939` records in `v0.2.0-candidate` and `124` records in `robustness_challenge_v1` are programmatically generated; `0` human reviews and `0` human Cohen's kappa exist.
- **AI-assisted annotations are NOT human-verified:** The `100` pilot records labeled by `gemini-3-flash-preview` carry status `ai_assisted_unverified_by_human` (`human_agreement_computed = false`).
- **Track A is exploratory (`N = 36`):** Only `3 / 37` (`8.11%`) ManTra intents map defensibly from `HWU64` (`increase_volume`, `decrease_volume`, `mute_volume`).
- **Track C is in-domain external NLU evaluation, NOT cross-domain generalization:** Track C compares `TF-IDF + LinearSVC` vs. `all-MiniLM-L6-v2` Centroid on official `CLINC150`, `HWU64`, and `BANKING77` splits and does **not** measure desktop automation or ManTra's 37-intent accuracy.
- **Safety execution tests used mocks:** All Phase 5A and Phase 5C routing evaluations used `unittest.mock.Mock` handlers and do **not** establish production OS safety.
- **Adaptive learning improvement was not demonstrated:** `B0` vs. `B4` showed `0.0000` difference (`0` correction rows in experimental SQLite tables); `CorrectionStore` gating is verified via unit tests only.
- **Historical `86.88%` accuracy is not independently reproduced:** The prior paper's `221`-utterance score cannot be merged with or cited as System B's performance.

---

## 1. What ManTra Is

**ManTra — Offline Desktop Intelligence** is a privacy-preserving Windows desktop automation assistant built with Python 3.12, PyQt5, `all-MiniLM-L6-v2` sentence embeddings, spaCy (`en_core_web_md`), RapidFuzz, SQLite, and local OS execution/speech modules (`HF_HUB_OFFLINE=1`).

## 2. Purpose of This Research Release

This orphan branch (`research-release`) publishes the complete, isolated benchmarking, safety-hardening, ablation, robustness, external-evaluation, and reproducibility framework developed across **Phases 1–7**, without modifying the production ManTra application on `main`.

## 3. Research Architecture

| System | Description | Key Characteristics |
|---|---|---|
| **System A (Frozen Original `869f5f1`)** | Unmodified production baseline | Divergent ontologies (`37` vs `42` labels), double-pass negation (`negated_negation`), `<0.38` ambiguity collapse |
| **System B (`research/system_b/`)** | Isolated research candidate | Unified 37-intent ontology, `[APP]`/`[FILE]`/`[FOLDER]` normalization, single-pass `negated_<intent>`, conflict-safe `ResearchMemoryBank`, dev-calibrated `oos_threshold=0.30` |
| **System B-Safe (`research/system_b_safe/`)** | Safety-hardened routing wrapper | Wraps frozen System B with 9-layer fail-closed `SafeExecutionRouterV2` (negation, domain OOS, multi-step, unresolved pronoun, macro, entity, confirmation gates) |

## 4. Directory Structure

```text
research-release/
├── README.md
├── RELEASE_MANIFEST.md
└── research/
    ├── MANTRA_COMPLETE_RESEARCH_REPORT.docx
    ├── requirements-research.txt
    ├── baselines/
    ├── configs/
    ├── datasets/
    ├── experiments/
    │   ├── phase_4/
    │   ├── phase_5a/
    │   ├── phase_5b/
    │   ├── phase_5c/
    │   ├── phase_5c_1/
    │   ├── phase_5c_2/
    │   ├── phase_5c_3/
    │   ├── phase_5c_4/
    │   └── phase_6/
    ├── metrics/
    ├── phase_7_final/
    ├── reports/
    ├── scripts/
    ├── system_b/
    ├── system_b_safe/
    └── tests/
```

## 5. Phase 1–7 Research Overview

- **Phases 1–2.3:** Production audit, ontology reconciliation (`intent_reconciliation.csv`), and frozen System A specification.
- **Phases 3A–3A.3:** Implementation and independent verification of `research/system_b/`.
- **Phases 3B–3B.2:** Construction of `v0.1.0-candidate` (`299`) and `v0.2.0-candidate` (`939`, grouped leak-free splits `572/183/184`).
- **Phases 4–4.1:** 5-system native benchmark comparison (`N = 184`) and audit identifying 5 NLU-to-handler misroutes.
- **Phase 5A:** `System B-Safe` (`SafeExecutionRouterV2`, 9 fail-closed guards, `53/53` tests).
- **Phases 5B–5B.1:** Controlled ablation (`B0`–`B5`, `N = 184`).
- **Phases 5C–5C.3:** Robustness challenge (`N = 124`), overlap/leakage reconciliation (`24/124` overlap with `v0.2.0`), and annotation pilot prep (`100` records).
- **Phases 5C.4–5C.4.1:** AI-assisted pilot labeling (`gemini-3-flash-preview`, `100` records) and public dataset integration (`HWU64`, `CLINC150`, `BANKING77`).
- **Phases 6.0–6.2:** External benchmarks (Tracks A, B1–B3, C) and `76/76` independent metric reproduction (`0` discrepancies).
- **Phase 7.0:** Claim audit, hash manifest (`34/34`), and final `CONDITIONAL PASS` consolidation.

## 6. Main Benchmark Results

### Native Benchmark (`v0.2.0-candidate` `test.jsonl`, `N = 184`)
| System | Accuracy (95% CI) | Macro-F1 (95% CI) | Median / P95 (ms) | McNemar $p$ vs Sys B |
|---|---|---|---:|---|
| Baseline A (Keyword) | 0.6141 `[0.5380, 0.6793]` | 0.5747 `[0.4726, 0.6229]` | 0.0579 / 0.1283 | `3.601e-08` |
| Baseline B (TF-IDF+SVM) | 0.4674 `[0.3967, 0.5380]` | 0.5194 `[0.4124, 0.5654]` | 2.0439 / 2.8677 | `3.211e-14` |
| Baseline C (MiniLM Raw) | 0.5978 `[0.5326, 0.6630]` | 0.5232 `[0.4322, 0.5801]` | 23.2515 / 27.9915 | `3.808e-08` |
| System A (Original) | 0.5380 `[0.4674, 0.6088]` | 0.4011 `[0.3333, 0.4598]` | 44.2688 / 59.7088 | `9.708e-12` |
| **System B (Candidate)** | **0.8533** `[0.8043, 0.8967]` | **0.7832** `[0.6878, 0.8329]` | 24.5961 / 28.4123 | — |

### Ablation (`B0`–`B5`, `N = 184`), Robustness (`N = 124`), and External Track B (`System B-Safe`)
- **Ablation (`B0` vs `B1`–`B5`):** Entity normalization (`B1`) `-21.74` pp ($p_{	ext{bonf}}=9.78 	imes 10^{-11}$); Negation (`B2`) `0%` vs `100%` block rate (`n=7`); Context (`B3`) `66.67%` vs `100%` (`n=3`); Adaptive (`B4`) `0.0000` diff; Base only (`B5`) `-25.54` pp ($p_{	ext{bonf}}=8.88 	imes 10^{-13}$).
- **Robustness (`N = 124`):** `System B-Safe` `0.7661` Acc / `0.7980` Macro-F1; standalone Entity F1 `0.7959`; unsafe mocked attempts reduced `11 → 4`.
- **Track B OOS Rejection (`System B-Safe`):** `BANKING77` (`3,080`): `TRR=0.8938` (`FAR=0.1062`); `CLINC150` (`1,000`): `TRR=0.8950` (`FAR=0.1050`); `HWU64` (`1,040`/`995`): `TRR=0.8163`/`0.8221`.

## 7. Dataset Sources and Licensing

Raw and normalized third-party datasets (`HWU64`, `CLINC150`, `BANKING77`) are **excluded** from redistribution on this branch. Upstream licenses and acquisition:
- **HWU64** (`11,036` records): `CC BY 4.0` (NLU-Evaluation-Data) / `Apache-2.0` (dialoglue) — Liu et al., IWSDS 2019.
- **CLINC150** (`23,700` records): `CC BY 3.0` — Larson et al., EMNLP 2019.
- **BANKING77** (`13,083` records): `CC BY 4.0` — Casanueva et al., NLP4ConvAI 2020.

Acquire locally via:
```powershell
python -m research.experiments.phase_5c_4.prepare_public_datasets
```

## 8. Installation and Environment

- Python `3.12.4`, Windows 11, CPU-only PyTorch (`2.12.1+cpu`), `sentence-transformers==5.6.0` (`all-MiniLM-L6-v2`), `spacy==3.8.14` (`en_core_web_md`), `scikit-learn==1.9.0`, `scipy==1.18.0`, `RapidFuzz==3.14.5`.
- Install research extras: `pip install -r research/requirements-research.txt`.

## 9. Reproduction Instructions

```powershell
python -m research.scripts.expand_native_dataset
python -m research.experiments.phase_4.run_phase4
python -m research.experiments.phase_5b.run_phase5b
python -m research.experiments.phase_5c.build_challenge_set
python -m research.experiments.phase_5c.run_phase5c
python -m research.experiments.phase_5c_4.prepare_public_datasets
python -m research.experiments.phase_6.run_phase6_1
```
*(Note: Phase 4/5B/5C/6 scripts importing production `System A` require the `main` branch production modules `core/` and `modules/` on `PYTHONPATH`.)*

## 10. Test Execution Instructions

```powershell
# Offline research unit & integrity suite (excluding Phase 5C.4/6.1 if public_data not yet downloaded)
python -m unittest discover -s research/tests -p "test_*.py" -v
```
After running `prepare_public_datasets`, all `62 / 62` tests pass (`Exit Code 0`).

## 11. Scientific Limitations

See `research/phase_7_final/phase_7_limitations_register.md` and `research/MANTRA_COMPLETE_RESEARCH_REPORT.docx` (Section 12.1) for all 11 documented limitations.

## 12. Citation and Attribution

Please attribute upstream public datasets (`HWU64`, `CLINC150`, `BANKING77`) to their respective authors and licenses listed in Section 7 and `research/experiments/phase_5c_4/public_dataset_manifest.json`.
