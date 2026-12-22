# Phase 5C.3 Proposed Annotation Guide Revision (`v2-draft`)

> **Preservation:** Original `phase_5c_2_annotation_guidelines.md` was not modified. This revision addresses 6 ambiguities identified during pilot preparation:

1. **Intent vs. Behavioral Flags:** Annotate `canonical_intent` as the underlying action even when `is_negated=true` (e.g., `"don't delete budget.xlsx"` → `canonical_intent="delete_file"`, `is_negated=true`), unless the utterance is a standalone cancellation (`"nevermind"`, `"not"`) where `canonical_intent="unknown"`.
2. **Negation Scope:** Distinguish grammatical negation of a command (`"don't..."`, `"never..."`, `"not open..."`) from non-command vocabulary (`"cancel the meeting"` → `is_negated=false, is_ambiguous=true`).
3. **Ambiguous Commands & Bare Verbs:** Single bare verbs requiring a target (`"start"`, `"launch"`, `"run it"`, `"do it"`) must be labeled `is_ambiguous=true` when no prior conversation turn resolves the target.
4. **Context-Dependent Pronouns:** For Turn 2+ in a `conversation_id`, `context_required=true` only when Turn 1 provides a single unambiguous entity type; conflicting Turn-1 types require `is_ambiguous=true`.
5. **Entity Boundaries & Multi-Dot / Quoted Paths:** Strip outer quotes in `entity_value` (`"C:\Users\Alex\plan.docx"` → `c:\users\alex\plan.docx`), include full multi-dot filenames (`release.v3.tar.gz`), and leave ordinary nouns (`"notes"` in `"my work on notes is done"`) empty.
6. **Unsupported vs. Unavailable:** `multi_step` commands take `expected_execution_disposition="unsupported_multi_step"`; macro recording/playback and screen OCR take `"unavailable_dependency"`.
