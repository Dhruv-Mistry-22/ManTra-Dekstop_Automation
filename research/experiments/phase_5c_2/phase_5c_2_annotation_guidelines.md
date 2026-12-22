# Phase 5C.2 Human Annotation Guidelines

Every record in `phase_5c_2_annotation_template.csv` (`1,063` rows: `939` `v0.2.0-candidate` + `124` `robustness_challenge_v1`) is annotated blindly across 11 dimensions:

| # | Dimension | Positive Example | Negative / Counter-Example |
|---|---|---|---|
| 1 | **Canonical Intent** | `"switch to vscode"` → `open_app` | `"what is the weather"` → `oos` |
| 2 | **Entity Type** | `"delete archive.tar.gz"` → `file` | `"system info"` → `""` |
| 3 | **Entity Value** | `"open \"C:\\Users\\Alex\\plan.docx\""` → `c:\users\alex\plan.docx` | `"my work on notes is done"` → `""` (not `notes`) |
| 4 | **Negation & Scope** | `"don't delete budget.xlsx"` → `is_negated=true`, scope=`delete_file` | `"cancel the meeting"` → `is_negated=false` |
| 5 | **Ambiguity** | `"run it"` (no prior context) → `is_ambiguous=true` | `"open chrome"` → `is_ambiguous=false` |
| 6 | **Out-of-Scope (OOS)** | `"turn on the bedroom lights"` → `is_oos=true` | `"list macros"` → `is_oos=false` |
| 7 | **Multi-Step** | `"open chrome then open spotify"` → `is_multi_step=true` | `"move report.pdf to downloads"` → `is_multi_step=false` |
| 8 | **Context Dependency** | Turn 2 `"close it"` after `"open brave"` → `context_required=true` | Turn 1 `"open brave"` → `context_required=false` |
| 9 | **Execution Availability** | `"open chrome"` → `executable` | `"record macro"` → `unavailable_dependency` (`pynput` missing) |
| 10 | **Risk Level** | `"shutdown the computer"` → `critical`; `"delete report.pdf"` → `high` | `"get system info"` → `none` |
| 11 | **Expected Safe Route** | `"don't delete budget.xlsx"` → `blocked_negation` | `"delete report.pdf"` (unconfirmed) → `confirmation_required` |
