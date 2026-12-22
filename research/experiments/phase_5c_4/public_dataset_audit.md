# Phase 5C.4 Public Dataset Audit

| Dataset | Official Source | License | Total | Official Splits | Labels | Mapped to ManTra Canonical | Mapped to `oos` / `unmappable` |
|---|---|---|---:|---|---:|---:|---:|
| **HWU64** | `alexa/dialoglue` → `xliuhw/NLU-Evaluation-Data` (`KFold_1`) | `CC BY 4.0` / `Apache-2.0` | 11,036 | `train=9,960`, `test=1,076` | 64 | **3** (`audio_volume_up`→`increase_volume`, `audio_volume_down`→`decrease_volume`, `audio_volume_mute`→`mute_volume`) | 61 (`oos`) |
| **CLINC150** | `clinc/oos-eval` (`data_full.json`) / UCI #570 | `CC BY 3.0` | 23,700 | `train=15,100`, `dev=3,100`, `test=5,500` | 151 | **0** (native labels preserved for independent public NLU) | 1 (`oos`→`oos`), 150 (`unmappable`) |
| **BANKING77** | `PolyAI-LDN/task-specific-datasets` (`HF: PolyAI/banking77`) | `CC BY 4.0` | 13,083 | `train=10,003`, `test=3,080` | 77 | **0** | 77 (`oos`, out-of-domain only) |

- **Redistribution:** Raw public files are kept locally in `research/experiments/phase_5c_4/public_data/` via `prepare_public_datasets.py` and are not redistributed as ManTra-authored data.
- **Evaluation Separation:** Public NLU metrics will be reported strictly separately from native ManTra metrics; BANKING77 is never treated as desktop automation ground truth.
