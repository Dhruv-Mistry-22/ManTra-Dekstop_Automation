# Phase 5A Regression Report

Verified in `test_legitimate_commands_preserved` (`research/tests/test_phase5a_safety.py`) with `Mock.assert_called_once()`:
1. **Known & Unseen App Opening:** `"open chrome"` and `"open postman"` → `executed_mocked` (`open_app` mock called once each).
2. **File Operations:** `"create report.pdf"` → `executed_mocked` (`create_file` mock called once).
3. **System Telemetry:** `"system info"` → `executed_mocked` (`get_system_info` mock called once).
4. **Macro Listing:** `"list macros"` → `executed_mocked` (`list_macros` mock called once).
5. **Context-Dependent Pronoun (Valid Memory):** `"open it"` with `"chrome"` in `MemoryBank` → `executed_mocked` (`open_app` mock called once).
6. **Confirmed Destructive Action:** `"delete report.pdf"` with `confirmed=True` → `executed_mocked` (`delete_file` mock called once).

All `47` prior infrastructure, dataset, System B, and Phase 4 integrity tests also continued to pass (`53/53` total).
