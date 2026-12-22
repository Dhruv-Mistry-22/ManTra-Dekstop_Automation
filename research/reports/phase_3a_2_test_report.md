# Phase 3A.2 Test Report

## Execution Summary
- **Command:** `.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v`
- **Complete Test Count:** `44` (`Ran 44 tests in 18.337s`)
- **Pass/Fail Summary:** `44` passed, `0` failed, `0` errors (`OK`)
- **Exit Code:** `0`

## Suite Breakdown

| Test File | Tests | Result | Key Verifications Added / Preserved |
|---|---:|---|---|
| `research/tests/system_b/test_ontology_and_entities.py` | 8 | **PASS (8/8)** | Multi-dot extensions (`archive.tar.gz`, `backup.sql.gz`, `project.test.config.json`), no `notes.txt`/`archive` folder overlap, ordinary words (`"my work on notes is done"`), Windows paths with spaces & quotes. |
| `research/tests/system_b/test_negation_and_safety.py` | 9 | **PASS (9/9)** | Standalone `"not"`, `"not open Chrome"`, `"don't cancel the meeting"`, `"cancel the meeting"`, empty/whitespace inputs, and `Mock.assert_not_called()` router safety proofs. |
| `research/tests/system_b/test_memory_adaptive_and_isolation.py` | 5 | **PASS (5/5)** | App/file/folder-only, same-type multiple, app+file & file+folder conflicts returning `None`, cross-instance memory isolation, DB isolation, `frequency >= 2`. |
| `research/tests/system_b/test_system_b_integration.py` | 9 | **PASS (9/9)** | Conflicting memory → `ambiguous` + router `clarification_required`, standalone `"not"` → `negated_unknown` + `blocked_negation`, `calibrate_oos_threshold()` `dev`-only + determinism + empty `dev`, cold/warm `all-MiniLM-L6-v2` determinism (`1e-5`), zero state mutation. |
| `research/tests/test_infrastructure.py` | 13 | **PASS (13/13)** | Schema, leakage, near-duplicate, class coverage, config, ontology reconciliation, and DB isolation checks. |

## Handler Non-Invocation Evidence
In `test_router_safety_proofs_handler_never_invoked` (`research/tests/system_b/test_negation_and_safety.py`):
- `unittest.mock.Mock()` handlers were registered in `SafeExecutionRouter(handlers=...)` for `shutdown_system`, `negated_shutdown_system`, `open_app`, `record_macro`, `negated_unknown`, `ambiguous`, and `oos`.
- Routing negated, ambiguous, OOS, unavailable-dependency, unconfirmed destructive, and standalone `"not"` predictions all passed `mock_shutdown.assert_not_called()`, `mock_open.assert_not_called()`, `mock_macro.assert_not_called()`, and `mock_unknown.assert_not_called()`.
