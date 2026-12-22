# Full Prediction-to-Execution Trace

> **Phase 2.1 Audit:** Read-only trace of `process_command()` → `detect_intent()` → `hybrid_predict()` → `execute_task()` routing using safe inputs and an isolated temporary SQLite database.

| # | Category | Input Utterance | `nlp_module` (`negated`, `entities`) | `normalize_utterance()` | `hybrid_predict()` (`intent`, `entity`, `conf`) | `detect_intent()` | `execute_task()` Branch & Outcome |
|---|---|---|---|---|---|---|---|
| 1 | App Command | `"open chrome"` | `negated=False`, `app='chrome'` | `'open [APP]'` | `('open_app', 'chrome', 1.0000)` | `'open_app'` | Matches `elif intent == "open_app"` → `open_or_switch_app('chrome')` (not executed in read-only trace). |
| 2 | File Operation | `"create file notes.txt"` | `negated=False`, `file='notes.txt'` | `'create file [FILE]'` | `('create_file', 'notes.txt', 0.9874)` | `'create_file'` | Matches `elif intent == "create_file"` → `create_file('notes.txt')` (not executed in read-only trace). |
| 3 | System Operation | `"what is my cpu usage"` | `negated=False`, all `None` | `'what is my cpu usage'` | `('get_system_info', '', 0.7325)` | `'get_system_info'` | Matches `elif intent == "get_system_info"` → `get_system_info()`. |
| 4 | Negated Command | `"don't open chrome"` | `negated=True`, `app='chrome'` | `"don't open [APP]"` | `('negation', '', 1.0000)` | `'negated_negation'` | No `negated_negation` branch in `execute_task()`; safely blocked via `else: return "❌ Unknown command..."` (no app launched). |
| 5a | Pronoun (empty mem) | `"open it"` | `negated=False`, all `None` | `'open it'` | `('ambiguous', '', 1.0000)` *(Step 0 intercepts first)* | `'ambiguous'` | Step 0 returns `'ambiguous'`; `execute_task()` falls through to `else: return "❌ Unknown command..."`. |
| 5b | Pronoun (mem=`chrome`) | `"open it"` | `negated=False`, `app='chrome'` (Step 0) | N/A (resolved to `"open chrome"`) | `('open_app', 'chrome', 1.0000)` | `'open_app'` | Step 0 resolves `it` → `chrome`, re-runs `process_command("open chrome")`, returns `'open_app'`. |
| 6 | Unknown / OOS | `"blorp xyzzy frobnicate"` | `negated=False`, all `None` | `'blorp xyzzy frobnicate'` | `('ambiguous', '', 0.2683)` | `'ambiguous'` | Below `0.38` threshold → `'ambiguous'`; `execute_task()` falls through to `else: return "❌ Unknown command..."`. |
| 7 | Unmapped Normalized Intent | `"switch to chrome"` | `negated=False`, `app='chrome'` | `'switch to [APP]'` | `('switch_app', 'chrome', 1.0000)` | `'switch_app'` | **Gap:** `switch_app` exists in `NORMALIZED_INTENT_EXAMPLES` but has **no** branch in `execute_task()`, falling through to `else: return "❌ Unknown command..."`. |
