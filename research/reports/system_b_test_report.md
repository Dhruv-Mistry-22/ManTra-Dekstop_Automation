# System B — Test Report (Phase 3A)

> **Scope:** Unit, integration, and research infrastructure verification only. No benchmark datasets were generated and no model accuracy comparisons were run.

## Test Execution Summary

- **Command:** `.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v`
- **Total Tests Run:** `33` (`Ran 33 tests in 6.480s`)
- **Result:** `OK`
- **Exit Code:** `0`

## Suite Breakdown

| Test File | Tests | Coverage | Status |
|---|---:|---|---|
| `research/tests/system_b/test_ontology_and_entities.py` | 5 | SB-1/SB-2 37-intent parity, SB-3 unavailable handlers, SB-4 aliases, entity extraction positive & negative cases | **PASS** |
| `research/tests/system_b/test_negation_and_safety.py` | 7 | SB-5 ordinary/destructive/cancellation/double negation, non-negated boundary (`notebook`), SB-7 confirmation gate & unavailable dependency routing | **PASS** |
| `research/tests/system_b/test_memory_adaptive_and_isolation.py` | 3 | `data/mantra_v2.db` rejection, `frequency >= 2` correction gate, read-only write guard, `ResearchMemoryBank` multi-turn & reset | **PASS** |
| `research/tests/system_b/test_system_b_integration.py` | 5 | End-to-end offline `all-MiniLM-L6-v2` inference, `fit()` split guard, alias+entity extraction, single-pass negation (`negated_shutdown_system`), `oos` vs `ambiguous`, multi-turn reset | **PASS** |
| `research/tests/test_infrastructure.py` | 13 | Phase 2/2.1/2.2 schema, leakage, near-duplicate, class coverage, DB isolation, config, serialization, and ontology reconciliation checks | **PASS** |
