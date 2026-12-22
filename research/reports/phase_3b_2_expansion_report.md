# Phase 3B.2 Expansion Report (`v0.1.0` → `v0.2.0-candidate`)

- **Prior Immutable Version:** `v0.1.0-candidate` (`299` records, preserved untouched in `research/datasets/native_mantra/`).
- **Expanded Version:** `v0.2.0-candidate` (`939` records in `research/datasets/native_mantra_v2/` — **3.14×** expansion).

## Expansion Highlights
1. **Entity-Rich Intents (`12` intents):** Expanded to `45–53` examples each (`15–23` paraphrase families) across `direct`, `conversational`, `informal`, `paraphrase`, and `alias` (`switch_app`, `open_file`, `list_directory`) styles.
2. **Realistic App & Path Diversity:** Included both `KNOWN_APPS` (`chrome`, `firefox`, `vscode`, `spotify`, `discord`, `excel`, `vlc`, `notepad`, `pycharm`, `teams`, `slack`, `zoom`, `outlook`, `word`, `calculator`) and **unseen apps** (`notion`, `obsidian`, `figma`, `postman`, `brave`), multi-dot files (`archive.tar.gz`, `backup.sql.gz`, `project.test.config.json`), and quoted Windows paths with spaces (`"C:\Users\Test User\Documents\quarterly_report.pdf"`).
3. **Behavioral & Safety Slices Expanded:**
   - `blocked_negation`: `14` → **`36`** examples across `15` negation families.
   - `clarification_required` (`ambiguous`): `10` → **`15`** examples.
   - `out_of_scope` (`oos`): `15` → **`20`** examples.
   - `unsupported_multi_step` (`multi_step`): `5` → **`10`** examples.
   - Multi-turn `context_required` conversations: `10` → **`15`** 2-turn conversations (`30` turns total).
