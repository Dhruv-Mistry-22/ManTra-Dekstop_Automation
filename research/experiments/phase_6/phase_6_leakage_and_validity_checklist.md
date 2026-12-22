# Phase 6.0 Leakage & Validity Checklist

- [x] **Frozen Systems Preserved:** System A (`869f5f1`), System B (`research/system_b/`), and System B-Safe (`research/system_b_safe/`) remain untouched.
- [x] **Zero Test-Set Tuning:** Neither `System B`'s `oos_threshold` (`0.30`) nor `SafeExecutionRouterV2` rules nor `LinearSVC` hyperparameters may be tuned on any public `test` split.
- [x] **Official Splits Preserved:** `HWU64` (`9,960`/`1,076`), `CLINC150` (`15,100`/`3,100`/`5,500`), and `BANKING77` (`10,003`/`3,080`) splits are locked to `public_dataset_manifest.json` SHA-256 hashes.
- [x] **Upstream Duplicate Sensitivity:** `CLINC150` (`2` `train&test`, `3` `train&dev`) and `BANKING77` (`7` `train&test`) repeats are documented and will be reported alongside full-split results.
- [x] **ManTra Overlap Disclosure:** `HWU64` (`13`) and `CLINC150` (`11`) overlaps with ManTra are logged for overlap-excluded sensitivity reporting.
- [x] **No Forced Mappings / No AI-as-Human Claims:** Only `3` HWU64 volume labels map to ManTra; `ai_annotation.csv` remains `ai_assisted_unverified_by_human`.
- [x] **Production & DB Isolation:** Production `core/`/`modules/`/`gui/` and `data/mantra_v2.db` remain completely isolated.
