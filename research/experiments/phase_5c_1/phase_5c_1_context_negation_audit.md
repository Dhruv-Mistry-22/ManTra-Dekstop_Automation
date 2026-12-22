# Phase 5C.1 Context & Negation Audit

Recalculated from saved predictions (`predictions/*.jsonl`):

| System | Context Dependency (`n=10`) | Negation Exact Intent (`n=12`) |
|---|---:|---:|
| `baseline_a_keyword` | `9 / 10` (`0.9000`) | `0 / 12` (`0.0000`) |
| `baseline_b_tfidf_svm` | `6 / 10` (`0.6000`) | `6 / 12` (`0.5000`) |
| `baseline_c_minilm_raw` | `7 / 10` (`0.7000`) | `7 / 12` (`0.5833`) |
| `system_a_original` | `9 / 10` (`0.9000`) | `0 / 12` (`0.0000` — emits `negated_negation`) |
| `system_b_frozen` | **`10 / 10` (`1.0000`)** | **`11 / 12` (`0.9167`)** |
| `system_b_safe_routed` | **`10 / 10` (`1.0000`)** | **`11 / 12` (`0.9167`)** |

- Memory reset between independent `conversation_id`s verified in `run_phase5c.py`.
- Negation blocking (`12/12` in System B / System B-Safe) is measured separately from exact negated intent classification (`11/12`; `don't stop listening` → `negated_mute_volume` vs `negated_oos`).
- Small slice denominators (`n=10`, `n=12`) preclude broad statistical generalizations.
