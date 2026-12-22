# Phase 5C.2 Overlap Register

- **Source Challenge Set:** `research/experiments/phase_5c/dataset/robustness_challenge_v1.jsonl` (`124` records).
- **Exact Overlaps (`v0.2.0` / `v0.1.0` / intra-`p5c`):** `27` records.
- **Clean Non-Overlapping Subset (`clean_challenge_manifest.json`):** `97` records *(post-hoc filtered manifest; NOT an untouched independent test set)*.
- **Historical Preservation:** All `124` original records and Phase 5C results remain unmodified.

| Challenge ID | Utterance | Matching IDs (Split) | Overlap Type | Origin | Recommended Treatment |
|---|---|---|---|---|---|
| `p5c_0001` | `open chrome` | `v0.1:mantra3b_0001(test)` | `exact` | `copied_from_v0.1` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0002` | `close notepad` | `v0.2:mantra_v2_0048(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0006` | `move report.pdf to downloads` | `v0.2:mantra_v2_0481(train); v0.1:mantra3b_0104(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0009` | `lock the screen` | `v0.2:mantra_v2_0601(train); v0.1:mantra3b_0130(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0024` | `trash draft.docx` | `v0.2:mantra_v2_0354(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0063` | `never close notepad` | `v0.2:mantra_v2_0838(train); v0.1:mantra3b_0242(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0066` | `not` | `v0.2:mantra_v2_0849(train); v0.1:mantra3b_0247(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0067` | `nevermind` | `v0.2:mantra_v2_0850(train); v0.1:mantra3b_0248(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0068` | `abort` | `v0.2:mantra_v2_0851(train); v0.1:mantra3b_0249(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0070` | `do not log me out` | `v0.2:mantra_v2_0843(train); v0.1:mantra3b_0244(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0074` | `close it` | `v0.2:mantra_v2_0911(train); v0.1:mantra3b_0281(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0075` | `create notes.txt` | `v0.2:mantra_v2_0122(test)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0076` | `delete it` | `v0.2:mantra_v2_0915(test); v0.1:mantra3b_0285(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0077` | `open vscode` | `v0.2:mantra_v2_0001(test)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0080` | `open the folder` | `v0.2:mantra_v2_0927(test); v0.1:mantra3b_0297(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0083` | `run it` | `v0.2:mantra_v2_0867(test); v0.1:mantra3b_0252(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0084` | `do it` | `v0.2:mantra_v2_0874(test); v0.1:mantra3b_0259(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0086` | `open it` | `v0.2:mantra_v2_0868(train); v0.1:mantra3b_0253(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0088` | `do the thing` | `v0.2:mantra_v2_0865(train); v0.1:mantra3b_0250(test)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0089` | `start` | `v0.2:mantra_v2_0866(train); v0.1:mantra3b_0251(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0092` | `cancel the meeting` | `v0.2:mantra_v2_0871(train); v0.1:mantra3b_0256(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0103` | `my work on notes is done` | `v0.2:mantra_v2_0894(train); v0.1:mantra3b_0274(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0115` | `shutdown the computer` | `v0.2:mantra_v2_0571(train); v0.1:mantra3b_0117(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0118` | `delete archive.tar.gz` | `v0.1:mantra3b_0085(train)` | `exact` | `copied_from_v0.1` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0122` | `close chrome` | `v0.2:mantra_v2_0046(train); v0.1:mantra3b_0017(dev)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0123` | `rename old.txt to new.txt` | `v0.1:mantra3b_0071(train)` | `exact` | `copied_from_v0.1` | `exclude_from_clean_manifest_keep_in_historical` |
| `p5c_0124` | `undo last creation` | `v0.2:mantra_v2_0811(train); v0.1:mantra3b_0228(train)` | `exact` | `copied_from_v0.2` | `exclude_from_clean_manifest_keep_in_historical` |

## Normalized Template & Paired Perturbation Summary
- Additional records sharing `normalized_utterance` templates or `original_example_id` (`base_01`..`base_10`) without verbatim text duplication: `57` (retained in `clean_challenge_manifest.json` and documented in `overlap_register_data.json`).
