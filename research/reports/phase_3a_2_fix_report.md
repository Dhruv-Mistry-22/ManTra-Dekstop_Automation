# Phase 3A.2 Fix Report

Targeted repair of the four findings from `phase_3a_1_independent_audit.md`. Zero production files, frozen System A (`869f5f1`), `data/mantra_v2.db`, or `requirements.txt` were modified.

---

## Fix 1 — Entity Extraction (`research/system_b/entities.py`)
- **Original Audit Finding:** Multi-dot extensions (`archive.tar.gz`) failed to match as files and triggered `folder='archive'`; `notes.txt` triggered `folder='notes'`; Windows paths with spaces were not extracted; ordinary words like `"notes"` in `"my work on notes is done"` became `[FOLDER]`.
- **Root Cause:** `_FILE_RE` matched only single extensions, `FOLDER_NAMES` ran on the unmasked utterance without contextual cues, and no Windows path regexes existed.
- **Fix Implemented:**
  1. Added `_QUOTED_WIN_PATH_RE`, `_UNQUOTED_WIN_FILE_RE`, and `_UNQUOTED_WIN_DIR_RE` supporting nested Windows paths with spaces and quoted paths.
  2. Extended `_FILE_RE` to support multi-dot extensions (`tar.gz`, `sql.gz`, `tar.bz2`, `tar.xz`, and compound stems like `project.test.config.json`).
  3. Masked matched file spans before folder matching, and gated bare `FOLDER_NAMES` matching behind `_FOLDER_CONTEXT_CUES`.
- **Before / After:**
  - `"delete archive.tar.gz"` → Before: `folder='archive'`, `'[FOLDER].tar.gz'` | After: `file='archive.tar.gz'`, `folder=''`, `'delete [FILE]'`.
  - `"delete notes.txt"` → Before: `file='notes.txt'`, `folder='notes'` | After: `file='notes.txt'`, `folder=''`.
  - `"my work on notes is done"` → Before: `folder='notes'`, `'my work on [FOLDER] is done'` | After: `folder=''`, `'my work on notes is done'`.
  - `r"open C:\Users\Test User\Documents\report.pdf"` → After: `file='c:\\users\\test user\\documents\\report.pdf'`, `folder=''`, `'open [FILE]'`.
- **Remaining Limitations:** Unseen app names not in `KNOWN_APPS` and bare folder names outside `_FOLDER_CONTEXT_CUES` remain unextracted rather than guessed.

## Fix 2 — Standalone Negation (`research/system_b/negation.py`, `research/system_b/classifier.py`)
- **Original Audit Finding:** Standalone `"not"` returned `is_negated=False` and bypassed negation safety.
- **Root Cause:** `_NEGATION_PATTERNS` omitted `\bnot\b`.
- **Fix Implemented:** Added `r"\bnot\b"` to `_NEGATION_PATTERNS` and set `is_ambiguous=True` when `is_negated and not working_text` in `classifier.py`, returning `intent="negated_unknown"`, `negated=True`, `is_ambiguous=True`.
- **Before / After:**
  - `"not"` → Before: `is_negated=False` | After: `is_negated=True`, `stripped_utterance=''`, classifier returns `negated_unknown` (`is_ambiguous=True`), router returns `blocked_negation` (`executed=False`).
- **Remaining Limitations:** `"Don't stop listening."` still routes to `negated_mute_volume` semantically (safely blocked, though underlying non-destructive intent reflects `"stop listening"` similarity).

## Fix 3 — Conflicting Contextual Memory (`research/system_b/memory.py`)
- **Original Audit Finding:** When `ResearchMemoryBank` held both `app` and `file`, `resolve_pronoun("it")` picked the most recent item instead of treating untyped pronouns as ambiguous.
- **Root Cause:** `resolve_pronoun()` called `get_last(None)` directly without checking distinct active `entity_type`s.
- **Fix Implemented:** Untyped pronouns (`"it"`, `"that"`) now resolve **only** when `len({entry["entity_type"] for entry in self._history}) == 1`. Conflicting entity types return `None`, causing `SystemBClassifier` to return `ambiguous`. Typed phrases (`"the app"`, `"the file"`) continue resolving to their matching type.
- **Before / After:**
  - `app='chrome'` + `file='report.pdf'` + `"open it"` → Before: `'report.pdf'` | After: `None` → `ambiguous` (`clarification_required`).

## Fix 4 — Missing Test Coverage (`research/system_b/router.py`, `research/tests/system_b/*.py`)
- Added optional `handlers` injection in `SafeExecutionRouter` for `unittest.mock.Mock.assert_not_called()` safety proofs.
- Added `if not dev_samples or not candidate_thresholds: return self.oos_threshold` guard in `calibrate_oos_threshold()`.
- Added regression tests across all 4 test modules for OOS calibration, cold/warm determinism, cross-instance memory isolation, entity edge cases, and router handler non-invocation.
