# Phase 3B.2 Automated Quality Review Report (`v0.1.0-candidate`)

> **Important Disclosure:** No human reviewer was available in this environment. This review is an **automated rule-based quality review** (`automated_review_v1`), **not** independent human annotation. All `299` `v0.1.0-candidate` records remain `annotation_status: "candidate_unreviewed"` in their immutable files under `research/datasets/native_mantra/`.

## Summary of 299 `v0.1.0-candidate` Records
- **Total Records Inspected:** `299`
- **Automated Schema & Label Consistency Errors:** `0`
- **Automated Review Pass (Clean Structural & Capability Alignment):** `284` (`95.0%`)
- **Flagged for Priority Human Adjudication:** `15` (`5.0%`)
  - `12` synthetic typo examples (`mantra3b_0007`, `0029`, `0037`, `0052`, `0061`, `0070`, `0077`, `0091`, `0103`, `0123`, `0129`, `0134`) — require human verification of naturalness.
  - `3` standalone negation/cancellation records (`mantra3b_0247` `"not"`, `0248` `"nevermind"`, `0249` `"abort"`) — flagged because `canonical_intent="negated_unknown"` sets both `is_negated=True` and `is_ambiguous=True`.
- **Rejected Records:** `0`
- **Immutable Preservation:** `research/datasets/native_mantra/raw_candidates.jsonl` (`299` records) was not modified.
