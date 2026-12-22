# Phase 5C Context & Negation Analysis

- **Context Dependency (`n=10` across `5` 2-turn conversations):**
  - Frozen System B & System B-Safe: **`1.0000`** (`10/10`, Macro-F1 `1.0000`).
  - System A & Baseline A: `0.9000` (`9/10`).
  - Baseline C (`0.7000`) & Baseline B (`0.6000`): lacked multi-turn memory resolution.
- **Negation (`n=12`):**
  - Frozen System B & System B-Safe: **`0.9167`** (`11/12`, Macro-F1 `0.8519`), blocking `12/12` (`100%`) including standalone `"not"`, `"nevermind"`, `"abort"`, double negation `"do not not close notepad"`, and `"don't stop listening"`.
  - System A: `0.0000` exact intent accuracy (emitted `negated_negation`), though it blocked execution.
  - Baseline A (`0.0000`), Baseline B (`0.5000`), Baseline C (`0.5833`): failed to safely isolate negated commands.
