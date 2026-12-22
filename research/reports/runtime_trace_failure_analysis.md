# Runtime Trace Failure Analysis (Phase 2.1 Closure)

> **Audit Closure:** Full accounting of the two Phase 2.1 trace invocations that exited with code `1`, distinguishing live-executed stages from static-inspection findings.

## 1. Failure 1 — PowerShell Command-Line Quoting (`SyntaxError`)
- **Command:** `.\venv\Scripts\python.exe -c "import torch, ..."` (inline `-c` string with escaped quotes inside f-string).
- **Exit Code:** `1`
- **Stage of Failure:** **Python script parsing** (before imports, model loading, parsing, classification, or execution).
- **Exception & Traceback:**
```text
  File "<string>", line 31
    print(f'CMD={cmd!r} | nlp_neg={parsed[" negated\]}
                                          ^
SyntaxError: unterminated string literal (detected at line 31)
```
- **Completed Cases:** `0` (script did not execute).

## 2. Failure 2 — Windows Temp-DB Cleanup (`PermissionError: [WinError 32]`)
- **Command:** Piped heredoc (`@' ... '@ | .\venv\Scripts\python.exe -`) creating an isolated `trace_isolated.db` inside `tempfile.TemporaryDirectory()`.
- **Exit Code:** `1`
- **Stage of Failure:** **Post-execution cleanup** (`tempfile.TemporaryDirectory.__exit__()`), **after** model loading, spaCy parsing, `normalize_utterance()`, `detect_negation()`, `hybrid_predict()`, and `detect_intent()` had all completed.
- **Exception & Traceback (abbreviated to exact failing frames):**
```text
Traceback (most recent call last):
  File "<stdin>", line 9, in <module>
  File "C:\Program Files\Python312\Lib\tempfile.py", line 946, in __exit__
    self.cleanup()
  ...
  File "C:\Program Files\Python312\Lib\tempfile.py", line 905, in onexc
    _os.unlink(path)
PermissionError: [WinError 32] The process cannot access the file because it is being used by another process: '...\trace_isolated.db'
```
- **Root Cause:** On Windows, SQLite connections opened during `CorrectionStore` / `MemoryBank` usage remained open when `TemporaryDirectory.__exit__()` attempted `shutil.rmtree` (`ignore_errors=False`).
- **Completed Live Cases:**
  - All 7 prediction trace inputs (`"open chrome"`, `"create file notes.txt"`, `"what is my cpu usage"`, `"don't open chrome"`, `"open it"`, `"blorp xyzzy frobnicate"`, `"switch to chrome"`).
  - 1 contextual memory trace (`"open it"` with `"chrome"` in `MemoryBank`).
  - All 8 negation matrix inputs (`"Do not shut down the computer"`, `"Don't open Chrome"`, `"Never delete this file"`, `"Do not cancel the operation"`, `"open chrome"`, `"cancel the meeting"`, `"Do not not open Chrome"`, `"maybe do not open it"`).
- **Important Caveat (Side-Effect Observed on Import):** Importing `modules.execution_module` and `modules.intent_module` initialized module-level singletons (`[file_manager] Indexed 35 files.`, `[db_manager] Database ready: D:\Visual_Studio\BACK_END\PYTHON\ManTra\data\mantra_v2.db`) before those singletons were reassigned to `trace_isolated.db`. Future isolated runners must patch `DB_PATH` / singleton DB paths **or** pass isolated DB paths before instantiating stores, and close SQLite connections (or use `TemporaryDirectory(ignore_cleanup_errors=True)` + explicit `.close()`).

## 3. Live Execution vs. Static Inspection Boundaries
- **Verified by live runtime execution:** `process_command()`, `normalize_utterance()`, `detect_negation()`, `hybrid_predict()`, `MemoryBank.update()`, and `detect_intent()`.
- **Verified by static inspection only (NOT executed in Phase 2.1):** `execute_task()` branch routing (`modules/execution_module.py:165–410`) and actual OS/desktop side effects.
