# Phase 3B.1 Final Audit Verdict

- **Verdict:** **CONDITIONAL PASS** — *Infrastructure is sound, but annotation and per-class coverage limitations must be acknowledged and/or addressed before evaluation.*

## Key Strengths Verified
1. Zero paraphrase-family leaks, zero conversation-ID leaks, zero cross-split exact duplicates, and zero cross-split `fuzz.ratio >= 95` near-duplicates across all `299` records.
2. All `37` canonical intents appear in `train`, `dev`, and `test`, and execution capability labels (`executable` vs `unavailable_dependency` vs `blocked_negation` vs `clarification_required` vs `out_of_scope` vs `unsupported_multi_step`) align with `intent_ontology.json`.
3. `build_dataset()` is record-deterministic (`SEED=202601`), isolated from `data/mantra_v2.db`, and honestly marks `annotation_status: "candidate_unreviewed"` and Cohen's $\kappa$ as unmeasured.

## Blocking / Non-Critical Limitations Requiring Attention
1. **Unverified Human Annotation:** All `299` examples are programmatic `candidate_unreviewed` records; human dual-annotation + Cohen's $\kappa$ has not been completed.
2. **Per-Class Test Sparsity:** `47 / 48` classes have `< 5` test examples (`1` test example for most intents; `0` test examples for 4 `negated_*` subclasses). Evaluation on this dataset must report **aggregate** metrics and aggregated safety/OOS slices rather than per-class claims, or expand test family counts before Phase 4.
3. **Public NLU Exporters Incomplete:** `acquire_and_preprocess.py` supports `clinc150` and `banking77` but lacks `hwu64` and `slurp` exporters.
4. **Line-Ending Portability:** `write_artifacts()` writes Windows `CRLF` rather than explicit `newline="\n"`.

**Stopping after Phase 3B.1.** Ready for your decision on whether to expand/refine the dataset or proceed to Phase 4 under these documented constraints.
