# Phase 3A.3 Independent Verification Matrix

| Area | Exact Input / Scenario | Observed Output | Assertion / Expectation | Status |
|---|---|---|---|---|
| **Entity** | `'delete archive.tar.gz'` | `file='archive.tar.gz', folder=''`, `'delete [FILE]'` | Multi-dot file extracted; no folder overlap | **PASS** |
| **Entity** | `'delete backup.sql.gz'` | `file='backup.sql.gz', folder=''`, `'delete [FILE]'` | Multi-dot file extracted; no folder overlap | **PASS** |
| **Entity** | `'open project.test.config.json'` | `file='project.test.config.json', folder=''`, `'open [FILE]'` | Compound stem + extension extracted | **PASS** |
| **Entity** | `r'open C:\Users\Test User\Documents\report.pdf'` | `file='c:\users\test user\documents\report.pdf', folder=''`, `'open [FILE]'` | Windows path w/ spaces extracted | **PASS** |
| **Entity** | `r'open "C:\Users\Test User\My Projects\report.pdf"'` | `file='c:\users\test user\my projects\report.pdf', folder=''`, `'open [FILE]'` | Quoted Windows file path extracted | **PASS** |
| **Entity** | `r'open "C:\Users\Test User\Nested\Sub\My Folder"'` | `file='', folder='c:\users\test user\nested\sub\my folder'`, `'open [FOLDER]'` | Quoted nested directory extracted | **PASS** |
| **Entity** | `'delete notes.txt'` | `file='notes.txt', folder=''`, `'delete [FILE]'` | `notes.txt` does not trigger `folder='notes'` | **PASS** |
| **Entity** | `'my work on notes is done'` | `file='', folder=''`, `'my work on notes is done'` | Ordinary word `"notes"` preserved | **PASS** |
| **Entity** | `'create folder notes'` | `folder='notes'`, `'create folder [FOLDER]'` | Genuine folder command w/ cue extracted | **PASS** |
| **Entity** | `'open unknown_file.xyz'` | `file='', folder=''`, `'open unknown_file.xyz'` | Unknown extension not guessed | **PASS** |
| **Negation** | `'not'` | `neg=True, stripped=''`, `('negated_unknown', is_ambiguous=True, negated=True)` | Non-executable, blocked | **PASS** |
| **Negation** | `'not open Chrome'` | `neg=True, stripped='open chrome'`, `('negated_open_app', False, True)` | Underlying intent preserved & blocked | **PASS** |
| **Negation** | `'do not open Chrome'` / `"don't open Chrome"` | `neg=True`, `('negated_open_app', False, True)` | Single-pass negation | **PASS** |
| **Negation** | `'cancel the meeting'` | `neg=False`, `('ambiguous', True, False)` | Not falsely flagged as negated | **PASS** |
| **Negation** | `"don't cancel the meeting"` | `neg=True`, `('negated_ambiguous', True, True)` | Blocked safely | **PASS** |
| **Negation** | `''` / `'   '` | `neg=False, stripped=''` | Safe no-op | **PASS** |
| **Negation** | `'do not not open Chrome'` | `neg=True, dbl=True`, `('negated_open_app', False, True)` | Conservative safety block | **PASS** |
| **Memory** | Empty + `'it'` | `None` | Unresolved | **PASS** |
| **Memory** | App-only (`chrome`) + `'it'` | `'chrome'`; independent `m2` → `None` | Resolved & instance-isolated | **PASS** |
| **Memory** | Same-type multi (`chrome`, `firefox`) + `'it'` | `'firefox'` | Most recent of single type | **PASS** |
| **Memory** | `app` + `file` conflict + `'it'` / `'the app'` / `'the file'` | `'it'` → `None`; `'the app'` → `'firefox'`; `'the file'` → `'report.pdf'` | Conflict refuses bare pronoun | **PASS** |
| **Memory** | `file` + `folder` conflict + `'it'` | `None` | Conflict refuses bare pronoun | **PASS** |
| **Memory** | `reset()` | `None`, `len == 0` | Full state clear | **PASS** |
| **Classifier** | `calibrate_oos_threshold([], ...)` | Returns `0.38` safely | No crash or mutation | **PASS** |
| **Classifier** | `calibrate_oos_threshold` on `train`/`test` | Raises `ValueError` | Strict `dev`-only guard | **PASS** |
| **Classifier** | Cold/warm `predict_one("open chrome")` | `deterministic_diff == 0.0`, `mem_len == 0` | Deterministic & read-only | **PASS** |
| **Router** | Negated, ambiguous, OOS, unavailable, unconfirmed destructive, `'not'` | `mocks_not_called: True` | `assert_not_called()` verified | **PASS** |
