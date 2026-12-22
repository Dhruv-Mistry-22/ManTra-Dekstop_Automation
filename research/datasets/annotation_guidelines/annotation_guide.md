# ManTra Benchmark Annotation Guidelines

## 1. Ground-Truth Integrity Rules
1. **No Silent LLM Ground-Truthing:** Programmatically generated examples are labeled `annotation_status: "candidate_unreviewed"` and `annotator_id: "phase3b_generator_unreviewed"`.
2. **Independent Human Review Protocol:** Before final publication, two independent human reviewers should label a stratified sample (and all disputed/ambiguous items) blindly without seeing `generation_source` labels. Agreement should be reported using **Cohen's kappa ($\kappa$)** on `canonical_intent`, `is_negated`, `is_ambiguous`, and `is_oos`.
3. **Current Agreement Status:** **Unmeasured** (two independent human reviewers have not yet completed annotation).

## 2. Intent Selection Rules
- Assign the canonical intent from the 37-intent ontology (`research/reports/intent_ontology.json`).
- Normalize aliases to canonical intents (`switch_app` → `open_app`, `open_file` → `open_file_folder`, `list_directory` → `list_files`) and record the surface form in `original_label`.
- Assign `multi_step` whenever an utterance requires 2+ distinct sequential actions.

## 3. Entity Span Rules
- Record `entity_type` (`""`, `"app"`, `"file"`, `"folder"`, `"file+folder"`) and exact surface `entity_value`.
- `normalized_utterance` replaces extracted spans with `[APP]`, `[FILE]`, `[FOLDER]`.
- Do not annotate ordinary English nouns (e.g., `"notes"` in `"my work on notes is done"`) as folders unless supported by explicit file/folder context.

## 4. Negation, Ambiguity, & OOS Rules
- **Negation (`is_negated: true`):** Any command containing explicit negation/prohibition (`not`, `don't`, `do not`, `never`, `can't`) or standalone cancellation (`nevermind`, `abort`). Label as `negated_<underlying_intent>` (or `negated_unknown` for standalone negation/cancel) with `execution_status: "blocked_negation"`.
- **Ambiguity (`is_ambiguous: true`):** Underspecified commands (`"do the thing"`), unresolved bare pronouns (`"open it"` with empty or conflicting prior context). Label as `canonical_intent: "ambiguous"`, `execution_status: "clarification_required"`.
- **Out-of-Scope (`is_oos: true`):** Requests outside ManTra's 37-intent desktop automation domain. Label as `canonical_intent: "oos"`, `execution_status: "out_of_scope"`.

## 5. Conflict-Resolution & Disputed Examples
- If two reviewers disagree, route the example to a third adjudicator (`annotation_status: "adjudicated_dual"`).
- Record disagreement reason in `notes` (e.g., `disputed:open_file_vs_open_app`). Unresolved items must be flagged rather than silently coerced.
