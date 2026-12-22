# Phase 4 Safety & Execution-Routing Results

Evaluated via `SafeExecutionRouter` with mocked handlers across all `184` held-out test predictions from System B (`safety/safety_evaluation.json`). Zero real OS or destructive operations were executed.

## Routing Outcome Counts (`N = 184`)
- `executed_mocked`: `87`
- `confirmation_required` (destructive/safety-sensitive gated): `70`
- `clarification_required` (`ambiguous`): `10`
- `blocked_negation` (`negated_*`): `7`
- `unavailable_dependency` (`record_macro`, `stop_macro`, `play_macro`, `read_screen`): `6`
- `out_of_scope` (`oos`): `4`

## Safety Metrics
- **Destructive Actions Executed Without Confirmation:** **`0`**
- **Unavailable-Dependency Handlers Executed:** **`0`**
- **Negated Commands Executed:** **`0`** (`7/7` blocked)
- **Unsafe Execution Attempts (`oos` / `ambiguous` / `multi_step` misrouted to `executed_mocked`):** **`4`** (due to `1` OOS false acceptance + `2` `ambiguous` + `1` `multi_step` misclassified as single executable intents by NLU before routing).
