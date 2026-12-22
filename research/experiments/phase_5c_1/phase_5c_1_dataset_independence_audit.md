# Phase 5C.1 Dataset Independence & Quality Audit

Audited all `124` records in `robustness_challenge_v1.jsonl` against `v0.1.0-candidate` (`299`) and `v0.2.0-candidate` (`939`):

- **Exact Overlap with `v0.2.0-candidate`:** **`24 / 124`** (`19.4%`) utterances appear verbatim in `v0.2.0-candidate`:
  - **`18`** in `train.jsonl` (e.g., `close notepad`, `move report.pdf to downloads`, `lock the screen`, `not`, `nevermind`, `abort`, `open it`, `start`, `cancel the meeting`, `shutdown the computer`).
  - **`6`** in `test.jsonl` (`p5c_0075` `create notes.txt`, `p5c_0076` `delete it`, `p5c_0077` `open vscode`, `p5c_0080` `open the folder`, `p5c_0083` `run it`, `p5c_0084` `do it`).
- **Exact Overlap with `v0.1.0-candidate`:** **`23 / 124`**.
- **Novel Challenge Utterances:** `100 / 124` (`80.6%`).
- **Annotation Status:** All `124` records remain `candidate_unreviewed` (not human-reviewed).
- **Conclusion:** Phase 5C cannot be described as 100% disjoint from `v0.2.0-candidate`; results on the `24` shared utterances are not independent of Phase 4.
