# Phase 6.1 Execution Report — Authorized External Benchmarks

- **Status:** Executed under Phase 6.0.1 authorization conditions (`Track C` renamed to **"In-Domain External NLU Benchmarks"**).
- **Preservation:** Zero modifications to production ManTra, System A (`869f5f1`), System B, System B-Safe, source datasets, or historical Phase 3B–5C.4 outputs (`post_execution_protected_hashes_verified: true`).

## 1. Track A — Direct Classification (`HWU64` Volume Subset, `N = 36`, Exploratory)
`decrease_volume=8`, `mute_volume=15`, `increase_volume=13` (`8.11%` of ManTra's 37-intent ontology):

| System | Accuracy (95% CI) | Macro F1 | Weighted F1 |
|---|---|---:|---:|
| `baseline_a_keyword` | `0.6667` `[0.5000, 0.8056]` | `0.4096` | `0.7872` |
| `baseline_b_tfidf_svm` | `0.6667` `[0.5000, 0.8056]` | `0.2615` | `0.7669` |
| `baseline_c_minilm_raw` | `0.6667` `[0.5000, 0.8056]` | `0.3000` | `0.7167` |
| `system_a_original` | **`0.7500`** `[0.6111, 0.8889]` | `0.3963` | **`0.7951`** |
| `system_b_frozen` | `0.6667` `[0.5000, 0.8333]` | `0.3319` | `0.7691` |
| `system_b_safe` | `0.5833` `[0.4167, 0.7500]` | `0.3008` | `0.7006` |

## 2. Track B — Out-of-Scope (OOS) Rejection (`TRR` / `FAR` / `OOS F1` / `AUROC`)

| Sub-Track (`N`) | `baseline_b_tfidf_svm` TRR (FAR) | `baseline_c_minilm_raw` TRR (FAR) | `system_a_original` TRR (FAR) | `system_b_frozen` TRR (FAR / AUROC) | `system_b_safe` TRR (FAR / OOS F1) |
|---|---|---|---|---|---|
| **B1: BANKING77** (`3,080`) | 0.2731 (0.7269) | 0.5425 (0.4575) | 0.6442 (0.3558) | 0.6968 (0.3032 / 0.9943) | **0.8938** (**0.1062** / **0.9415**) |
| **B2: CLINC150** (`1,000`) | 0.1820 (0.8180) | 0.5830 (0.4170) | 0.8800 (0.1200) | 0.8670 (0.1330 / 0.9947) | **0.8950** (**0.1050** / **0.9372**) |
| **B3: HWU64 Full** (`1,040`) | 0.2087 (0.7913) | 0.4673 (0.5327) | 0.7385 (0.2615) | 0.7067 (0.2933 / 0.9914) | **0.8163** (**0.1837** / **0.8918**) |
| **B3: HWU64 Clean** (`995`) | 0.2090 (0.7910) | 0.4804 (0.5196) | 0.7568 (0.2432) | 0.7156 (0.2844 / 0.9916) | **0.8221** (**0.1779** / **0.8950**) |

*(B2 ManTra-overlap-excluded sensitivity matched `B2_clinc150_full` identically because none of the 11 CLINC150-ManTra overlaps were in `oos_test`.)*

## 3. Track C — In-Domain External NLU Benchmarks (Not Cross-Domain)

| Dataset (Test `N` / Classes) | `TF-IDF + LinearSVC` Acc (95% CI) / Macro-F1 | `all-MiniLM-L6-v2` Centroid Acc (95% CI) / Macro-F1 | Dedup `N` Acc (`SVM` / `MiniLM`) |
|---|---|---|---|
| **CLINC150** (`5,500` / `151`) | `0.7647` `[0.7535, 0.7756]` / `0.8299` | `0.7569` `[0.7453, 0.7678]` / `0.8269` | `5,498`: `0.7648` / `0.7570` |
| **HWU64** (`1,076` / `64`) | `0.8634` `[0.8429, 0.8829]` / `0.8624` | `0.8587` `[0.8383, 0.8792]` / `0.8525` | `1,076`: `0.8634` / `0.8587` |
| **BANKING77** (`3,080` / `77`) | **`0.8938`** `[0.8831, 0.9049]` / **`0.8940`** | `0.8494` `[0.8364, 0.8620]` / `0.8478` | `3,073`: `0.8936` / `0.8490` |

## 4. Track Verdicts & Overall Verdict
- **Track A:** **CONDITIONAL PASS** (exploratory `N=36`, 3 volume intents only).
- **Track B1, B2, B3:** **PASS** (strong OOS rejection verified; `System B-Safe` cuts FAR to `10.50%–18.37%`).
- **Track C:** **PASS** (renamed to In-Domain External NLU Benchmarks; upstream-deduplicated sensitivity reported).
- **Overall Phase 6.1 Verdict:** **CONDITIONAL PASS** — Ready for Phase 7 paper consolidation with Track A exploratory boundaries and Track C in-domain framing preserved.
