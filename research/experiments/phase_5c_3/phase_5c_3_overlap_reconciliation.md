# Phase 5C.3 Overlap Reconciliation Report (`24` vs `27`)

- **Phase 5C.1 Count (`24`):** Exact matches between `robustness_challenge_v1.jsonl` (`124` records) and **`v0.2.0-candidate` only** (`18` in `train.jsonl` + `6` in `test.jsonl` = `24`).
- **Phase 5C.2 Count (`27`):** Exact matches across **`v0.2.0-candidate` + `v0.1.0-candidate` + intra-Phase-5C** (`24 + 3 = 27`).
- **Conclusion:** Both counts are **mathematically correct under their respective scopes** (`27` is the true multi-dataset exclusion count for `clean_challenge_manifest.json` (`97` remaining)).

## Exact 3-Record Difference (`27 - 24`)

| Challenge ID | Utterance | Matched ID | Dataset Version | Split | Explanation |
|---|---|---|---|---|---|
| `p5c_0001` | `"open chrome"` | `mantra3b_0001` | `v0.1.0` | `test` | Present in `v0.1.0-candidate`, absent from `v0.2.0-candidate` (`open chrome` wasn't emitted in `v0.2.0` due to `fam_idx` entity rotation). |
| `p5c_0118` | `"delete archive.tar.gz"` | `mantra3b_0085` | `v0.1.0` | `train` | Present in `v0.1.0-candidate`, absent from `v0.2.0-candidate`. |
| `p5c_0123` | `"rename old.txt to new.txt"` | `mantra3b_0071` | `v0.1.0` | `train` | Present in `v0.1.0-candidate`, absent from `v0.2.0-candidate`. |

- **Intra-Phase-5C Duplicates:** `0` (`seen_chal` confirmed all `124` Phase 5C utterances are unique within Phase 5C).
- Full 27-row record matrix saved in `phase_5c_3_overlap_record_matrix.csv`.
