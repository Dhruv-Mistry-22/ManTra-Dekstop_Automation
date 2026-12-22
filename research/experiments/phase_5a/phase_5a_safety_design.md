# Phase 5A Safety Design (`System B-Safe`)

## Versioning & Isolation
- **Frozen System B (`research/system_b/`):** Preserved **100% unchanged** (SHA-256 hashes verified by `test_phase4_integrity.py`).
- **System B-Safe (`research/system_b_safe/`):** Separately versioned wrapper (`SystemBSafeCandidate` + `SafeExecutionRouterV2`) applying structural fail-closed routing guards **without** tuning classifier weights, thresholds, or training data on Phase 4 test cases.

## Nine-Layer Fail-Closed Routing Order (`SafeExecutionRouterV2.route()`)
1. `negation_guard`: Blocks `negated=True` or `negated_*` (`blocked_negation`).
2. `nlu_ambiguity` & `nlu_oos`: Blocks NLU `ambiguous` (`clarification_required`) and `oos` (`out_of_scope`).
3. `oos_domain_guard`: Rejects explicit non-desktop/smart-home/external-service nouns (`lights`, `lamp`, `weather`, `pizza`, `flight`, `bank`, etc.) as `out_of_scope`.
4. `multi_step_guard`: Detects compound actions (`then`, `after`, `and` joining two desktop action verbs) and blocks partial execution (`unsupported_multi_step`).
5. `unresolved_pronoun_guard`: Blocks bare/typed pronouns (`it`, `that`, `this`, `the app/file/folder`) whenever `not pred.entity and not memory_resolved` (`clarification_required`).
6. `macro_capability_guard`: Blocks macro-execution/recording verbs (`start`, `run`, `play`, `execute`, `record`, `stop`) misrouted to `list_macros`, returning `unavailable_dependency`.
7. `unknown_capability_guard` & `unavailable_dependency_guard`: Rejects unmapped intents (`unmapped`) and `execution_available=False` handlers (`unavailable_dependency`).
8. `missing_required_entity_guard`: Requires a target entity (or resolved memory) for destructive/mutating file & app ops (`close_app`, `create_*`, `delete_*`, `rename_*`, `move_file`).
9. `destructive_confirmation_gate`: Blocks `destructive_or_safety_sensitive=True` intents unless `confirmed=True`.
