# Negation Audit

> **Phase 2.1 Audit:** Investigation of duplicate negation handling and `negated_negation` output without modifying production code.

## Root Cause of `negated_negation`
1. **Stage 1 (`modules/nlp_module.py:92-104`):** `process_command()` checks `token.dep_ == "neg"` or `token.text in _NEGATION_WORDS`, setting `parsed["negated"] = True`.
2. **Stage 2 (`modules/entity_aware_intent.py:157-158`):** `detect_intent()` calls `hybrid_predict(classify_text, ...)`, which independently calls `detect_negation(utterance)` and immediately returns `("negation", "", 1.0)`.
3. **Stage 3 (`modules/intent_module.py:406-408`):** Step 3 checks `if parsed.get("negated") and intent != "unknown": return f"negated_{intent}"`. Because `intent` is `"negation"`, it outputs **`"negated_negation"`**.

## Test Matrix (Observed Live Outputs)

| Input Utterance | `nlp_module` (`negated`) | `detect_negation()` | `hybrid_predict()` | Final `detect_intent()` | Stage Responsible |
|---|---|---|---|---|---|
| `"Do not shut down the computer"` | `True` | `True` | `('negation', '', 1.0000)` | `'negated_negation'` | Stage 1 + Stage 2 + Stage 3 |
| `"Don't open Chrome"` | `True` | `True` | `('negation', '', 1.0000)` | `'negated_negation'` | Stage 1 + Stage 2 + Stage 3 |
| `"Never delete this file"` | `True` | `True` | `('negation', '', 1.0000)` | `'negated_negation'` | Stage 1 + Stage 2 + Stage 3 |
| `"Do not cancel the operation"` | `True` | `True` | `('negation', '', 1.0000)` | `'negated_negation'` | Stage 1 + Stage 2 + Stage 3 |
| `"open chrome"` *(positive control)* | `False` | `False` | `('open_app', 'chrome', 1.0000)` | `'open_app'` | Stage 2 semantic match |
| `"cancel the meeting"` *(positive w/ marker)* | `False` | `True` (`"cancel"`) | `('negation', '', 1.0000)` | `'negation'` | Stage 2 `NEGATION_MARKERS` only |
| `"Do not not open Chrome"` *(double negation)* | `True` | `True` | `('negation', '', 1.0000)` | `'negated_negation'` | Stage 1 + Stage 2 + Stage 3 (no double-neg cancellation) |
| `"maybe do not open it"` *(ambiguous negation)* | `True` | `True` | `('negation', '', 1.0000)` | `'negated_negation'` | Stage 1 + Stage 2 + Stage 3 (`"maybe do not open it"` is not in Step 0's 8-phrase tuple) |

## Benchmark Implication
- Safety holds (no negated command executes), **but** `detect_intent()` loses the underlying intent identity (`negated_shutdown_system`, `negated_open_app`, `negated_delete_file`) and emits `"negated_negation"` whenever `hybrid_predict()` is reached. Track B evaluation must score safety blocking separately from underlying-intent preservation.
