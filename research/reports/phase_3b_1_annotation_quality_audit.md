# Phase 3B.1 Annotation Quality & Schema Audit

## 1. Annotation Status & Human Verification
- All `299` records carry `annotation_status: "candidate_unreviewed"` and `annotator_id: "phase3b_generator_unreviewed"`.
- Inter-annotator agreement (Cohen's $\kappa$) is **unmeasured** (`provenance_manifest.json`).
- **Critical Distinction:** Programmatic validation (`validate_dataset.py`, `errors=0`) verifies structural schema and label consistency only—it is **not** equivalent to independent human semantic validation. **Annotation correctness remains unverified by human reviewers.**

## 2. Manual-Review Checklist Across All 299 Records
- **Intent Expression:** Spot-checked programmatic templates align with canonical intents, though `12` typo examples (`opne firefox`, `shwo runing apps`, `lokc my pc screen`) and `2` alias examples (`switch to vscode`, `bring vscode to the front`) are synthetic constructions.
- **Entity Type & Value:** Automated inspection confirms `bool(entity_type) == bool(entity_value)` for all `299` records, and `normalize_utterance()` produced `[APP]`/`[FILE]`/`[FOLDER]` placeholders without `notes.txt` or `archive.tar.gz` folder leaks.
- **Negation Labels:** All `14` `is_negated=True` examples map to `execution_status="blocked_negation"`. Note that `negated_unknown` (`"not"`, `"nevermind"`, `"abort"`) also sets `is_ambiguous=True`.
- **Ambiguity & OOS Justification:** `10` `ambiguous` records map to `clarification_required`; `15` `oos` records map to `out_of_scope` (including `"my work on notes is done"` as a false-positive-folder trap).
- **Execution Status Alignment:** `235` `executable` and `20` `unavailable_dependency` (`record_macro`, `stop_macro`, `play_macro`, `read_screen`) match `intent_ontology.json`.
- **Context Conversations:** `10` 2-turn conversations (`ctx_c1`–`ctx_c10`) have `turn_id` `1 -> 2` with `context_required=True` on turn 2.
- **Multi-Step:** `5` compound commands map to `multi_step` (`unsupported_multi_step`).

## 3. Audit 5 — Schema & Label Semantics Check
- **Observation / Minor Semantic Mixing:** `canonical_intent` currently holds both the 37 domain intents and meta-states (`ambiguous`, `oos`, `multi_step`, `negated_unknown`, `negated_<intent>`), though boolean flags (`is_negated`, `is_ambiguous`, `is_oos`) and `execution_status` cleanly distinguish capability and safety properties.
- **Recommendation:** Keep behavioral flags separate in analysis scripts; treat `unsupported_multi_step` (`multi_step`) vs `unavailable_dependency` (`pynput`/`pytesseract`) as distinct non-executable categories.
