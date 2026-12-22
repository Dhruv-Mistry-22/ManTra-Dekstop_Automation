# Phase 5C.4.1 Independent Dataset Integration Audit

- **Verdict:** **PASS** — All three public datasets (`47,819` records total), explicit label mappings (`292` external labels), overlap checks, and blind AI-assisted pilot annotations (`100` records) are independently verified with zero modifications to frozen systems.

## 1. Independent Dataset & Hash Verification
- **HWU64 (`xliuhw/NLU-Evaluation-Data` `KFold_1` via `alexa/dialoglue`, `CC BY 4.0`):** `11,036` records (`train=9,960`, `test=1,076`), `64` labels, `hash_ok=True`. Upstream cross-split exact duplicates: `0`.
- **CLINC150 (`clinc/oos-eval` `data_full.json`, `CC BY 3.0`):** `23,700` records (`train=15,100`, `dev=3,100`, `test=5,500`), `151` labels (`150` + `oos`), `hash_ok=True`. Upstream official splits contain `2` `train&test` and `3` `train&dev` exact-text repeats (preserved as official splits).
- **BANKING77 (`PolyAI-LDN/task-specific-datasets`, `CC BY 4.0`):** `13,083` records (`train=10,003`, `test=3,080`), `77` labels, `hash_ok=True`. Upstream official splits contain `7` `train&test` exact-text repeats.

## 2. Label Mapping Review (`phase_5c_4_1_mapping_review.csv`, `292` Labels)
- **Defensible Semantic Matches (`3 / 292`):** Only HWU64 `audio_volume_up` → `increase_volume`, `audio_volume_down` → `decrease_volume`, and `audio_volume_mute` → `mute_volume`.
- **Unsupported / Unrelated Domains (`289 / 292`):** `61` HWU64 non-desktop/IoT/assistant labels (`oos`), `1` CLINC150 `oos` → `oos`, `150` CLINC150 native intents (`unmappable`), and `77` BANKING77 intents (`oos`). Zero forced mappings.

## 3. Overlap with ManTra (`v0.2.0` + `robustness_challenge_v1`)
- HWU64: `13` exact overlaps (volume/mute phrases).
- CLINC150: `11` exact overlaps (general conversational/OOS phrases).
- BANKING77: `0` exact overlaps.

## 4. Research Suitability Matrix (Strict Separation)
- **A. Direct Intent Classification (Native Public NLU Track):** Evaluate `CLINC150` (150-way + OOS), `HWU64` (64-way), and `BANKING77` (77-way) using their **own** official train/test splits and native labels to benchmark `all-MiniLM-L6-v2` vs `TF-IDF + LinearSVC` without claiming desktop automation.
- **B. Out-of-Scope (OOS) Rejection Against ManTra's 37-Intent Ontology:** Evaluate `CLINC150` (`oos` + non-desktop intents), `HWU64` (`61` non-volume intents), and `BANKING77` (`3,080` test banking queries) as **OOS rejection** inputs against System B / System B-Safe.
- **C. Direct ManTra Canonical Intent Transfer:** Only the `3` HWU64 volume classes (`audio_volume_up/down/mute`) in `HWU64` test (`n=1,076` total) support direct desktop-intent mapping.
- **D. Prohibited Claims:** `BANKING77` and `CLINC150` in-scope accuracies must **never** be cited as ManTra desktop automation accuracy.

## 5. AI Annotation Audit (`100` Pilot Records)
- `annotation_status="ai_assisted_unverified_by_human"`, `human_agreement_computed=False`, `0` missing/invalid labels, `p5c_0065` (`"do not not close notepad"`) remains explicitly flagged `uncertainty_flag=true`, `hidden_reference_labels.jsonl` untouched, and `phase_5c_3_annotator_A.csv` / `B.csv` hashes unchanged.

## 6. Recommended Phase 6 Evaluation Design
1. **Track 1 (Public NLU Generalization):** Evaluate `all-MiniLM-L6-v2` vs `TF-IDF + LinearSVC` on `CLINC150` (`5,500` test), `HWU64` (`1,076` test), and `BANKING77` (`3,080` test) using their official splits and native labels.
2. **Track 2 (Cross-Domain OOS Rejection for System B & System B-Safe):** Evaluate OOS false-acceptance rate on `BANKING77` (`3,080` test) and `CLINC150` `oos_test` (`1,000` records) + `HWU64` non-volume test subset, plus direct volume-intent accuracy on the `3` mapped HWU64 classes.
3. **Track 3 (Paper Consolidation & Final Audit):** Keep all public scores strictly separated from native ManTra (`v0.2.0` + `robustness_challenge_v1`) tables.
