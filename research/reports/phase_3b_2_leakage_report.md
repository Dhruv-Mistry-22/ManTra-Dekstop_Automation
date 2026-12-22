# Phase 3B.2 Leakage & Split Integrity Report (`v0.2.0-candidate`)

## 1. Split Integrity Results (`939` Records: `train=572`, `dev=183`, `test=184`)
- **Paraphrase-Family Cross-Split Leaks:** `0` (`333` train / `105` dev / `105` test disjoint families).
- **Conversation-ID Cross-Split Leaks:** `0` (all `15` multi-turn conversations stay intact in their assigned split).
- **Exact Cross-Split Duplicate Utterances:** `0`
- **Cross-Split RapidFuzz `fuzz.ratio >= 95` Pairs:** `0`
- **App-Pool Split Partitioning:** `APPS_TRAIN_POOL` (`chrome`, `spotify`, `notepad`, `discord`, `vlc`, `excel`, `word`, `pycharm`, `notion`, `figma`), `APPS_DEV_POOL` (`firefox`, `teams`, `slack`, `outlook`, `obsidian`), and `APPS_TEST_POOL` (`vscode`, `zoom`, `calculator`, `brave`, `postman`) are disjoint across splits for `open_app` and `close_app` template instantiations.

## 2. Limitations of Lexical Similarity Checks
- `rapidfuzz.fuzz.ratio >= 95` detects surface-form near-duplicates only. It does **not** prove the absence of semantic similarity across splits (e.g., `"create report.pdf"` vs `"make a new file named report.txt"`). Primary leakage prevention relies on grouped splitting by `paraphrase_family_id`, `conversation_id`, and split-disjoint syntactic templates.
