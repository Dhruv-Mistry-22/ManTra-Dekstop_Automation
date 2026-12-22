# Phase 5C Final Verdict

- **Verdict:** **CONDITIONAL PASS** — *All Phase 5C robustness, safety-routing, entity, context/negation, runtime, and statistical evaluations executed cleanly with protected hashes unchanged; however, findings are conditioned on the following documented limitations:*

## Unresolved Limitations & Exploratory Boundaries
1. **Unreviewed Challenge Set:** All `124` records in `robustness_challenge_v1.jsonl` are `candidate_unreviewed` programmatic examples (no human dual-annotation).
2. **Typo-Noise Vulnerability:** Typo perturbations (`opne chorme`, `lck the scren`) degraded System B (`-0.50`) and System A (`-0.50`) relative to `clean_baseline`.
3. **Remaining `System B-Safe` Gaps (`4` cases):** Single-verb `"start"` / `"launch"` reached `open_app` (`open_app` lacked a strict `missing_required_entity_guard`), and 2 unseen OOS phrasings (`"translate good night to french"`, `"check my savings account balance"`) exceeded `0.30` cosine similarity without matching `_OOS_DOMAIN_RE`.
4. **Small Per-Category Sample Sizes (`n = 10..12`):** Category breakdowns are exploratory and cannot support per-category statistical significance claims.
5. **Aggregate Accuracy Parity w/ Baselines B & C on Challenge Set:** On `N = 124`, `system_b_frozen`, `baseline_b_tfidf_svm`, and `baseline_c_minilm_raw` all scored `0.7581` Accuracy (`McNemar p = 1.0`), while System B / System B-Safe led substantially on Macro-F1 (`0.7320` / `0.7980` vs `0.6288` / `0.5923`), context (`1.00`), and negation (`0.9167`).

**Stopping after Phase 5C.** Ready for your review before Phase 6 or paper drafting.
