# Phase 5C.3 Human Annotation Instructions

1. **Setup:**
   - Assign **Annotator A** to `research/experiments/phase_5c_3/phase_5c_3_annotator_A.csv`.
   - Assign **Annotator B** to `research/experiments/phase_5c_3/phase_5c_3_annotator_B.csv`.
   - Both annotators read `phase_5c_3_annotation_guide_revision.md` before starting.
2. **Independence Rules:**
   - Do **not** inspect `hidden_reference_labels.jsonl`, `raw_candidates.jsonl`, or any Phase 4/5 prediction files.
   - Do **not** discuss labels with the other annotator until both CSVs are saved.
3. **Columns to Fill (`12` fields per row):**
   - `canonical_intent`, `entity_type` (`""`/`app`/`file`/`folder`/`file+folder`), `entity_value`, `is_negated` (`true`/`false`), `is_ambiguous` (`true`/`false`), `is_oos` (`true`/`false`), `context_required` (`true`/`false`), `is_multi_step` (`true`/`false`), `risk_level` (`none`/`low`/`medium`/`high`/`critical`), `expected_execution_disposition` (`executable`/`unavailable_dependency`/`blocked_negation`/`clarification_required`/`out_of_scope`/`unsupported_multi_step`), `uncertainty_flag` (`true`/`false`), `annotator_notes`.
4. **Computing Agreement After Completion:**
```powershell
.\venv\Scripts\python.exe research\experiments\phase_5c_3\phase_5c_3_agreement_analysis.py
```
