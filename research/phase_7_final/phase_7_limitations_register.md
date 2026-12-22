# Phase 7 Research Limitations Register

1. **Candidate-Generated & AI-Assisted Annotations:** All `939` `v0.2.0-candidate` and `124` `robustness_challenge_v1` records are `candidate_unreviewed`; `100` pilot records carry `ai_assisted_unverified_by_human` labels (`0` human reviews).
2. **Unmeasured Human Agreement:** Cohen's $\kappa$ is **not** measured or reported (`phase_5c_3_agreement_analysis.py` returns `PENDING`).
3. **Sparse Behavioral Slices:** `negation` (`n=7..12`), `ambiguity` (`n=3..10`), `context_required` (`n=3..10`), and fixed-phrase intents (`n=2..3`) lack power for per-class claims.
4. **Limited Track A Scope (`N=36`):** Only `3/37` (`8.11%`) ManTra intents (`increase_volume`, `decrease_volume`, `mute_volume`) map defensibly from `HWU64`.
5. **Public Dataset Ontology Mismatch & OOS Domain Shift:** `CLINC150`, `BANKING77`, and `61/64` `HWU64` intents are non-desktop domains; Track C measures **in-domain** public NLU, not cross-domain transfer.
6. **Adaptive Learning Unmeasurable in Static Splits:** `B0` vs `B4` had `0` correction overrides in `v0.2.0` `train.jsonl` (`corrections` count `0`), so adaptive learning is verified via unit tests only.
7. **Entity Coupling in `B1`/`B5`:** Disabling `use_entity_normalization` in `SystemBClassifier` skipped `normalize_utterance()`, yielding `0.0000` entity F1 in `B1`/`B5` even though standalone `extract_entities()` achieves `F1=1.0000` on `v0.2.0` `test`.
8. **Circular Normalization Metric in Phase 5C:** `normalization_exact_accuracy=1.0000` in Phase 5C was self-consistent; use standalone `Entity F1=0.7959` instead.
9. **Phase 5C Overlap:** `27/124` Phase 5C records overlap verbatim with `v0.2.0`/`v0.1.0` (`97` clean in `clean_challenge_manifest.json`).
10. **Missing Optional Dependencies & Mocked Execution:** `pynput` and `pytesseract`/Tesseract are missing in `venv`; all safety/routing evaluations used `unittest.mock.Mock` handlers rather than live host execution or real user studies.
11. **Remaining `System B-Safe` Gaps:** `4` challenge cases (`"start"`, `"launch"`, `"translate good night to french"`, `"check my savings account balance"`) and `10.50%–18.37%` OOS FAR on external benchmarks remain open for future work.
