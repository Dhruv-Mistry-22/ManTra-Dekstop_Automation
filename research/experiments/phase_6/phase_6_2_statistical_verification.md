# Phase 6.2 Statistical Verification

Independently recomputed paired exact McNemar's tests (`scipy.stats.binomtest`) directly from `phase_6_1_raw_predictions/*.jsonl`:

- **Track A (`N = 36`, `m = 4` Bonferroni):**
  - `baseline_a_keyword`, `baseline_b_tfidf_svm`, `baseline_c_minilm_raw` vs `system_b_frozen`: `5` vs `5` discordant, $p_{\text{exact}} = 1.0$, $p_{\text{bonf}} = 1.0$ (**Underpowered / Non-significant**).
  - `system_a_original` vs `system_b_frozen`: `3` vs `0` discordant, $p_{\text{exact}} = 0.25$, $p_{\text{bonf}} = 1.0$ (**Underpowered / Non-significant**).
- **Track C (`m = 3` Bonferroni, `tfidf_svm` vs `minilm_centroid`):**
  - `CLINC150` (`5,500`): `295` vs `252`, $p_{\text{exact}} = 7.243 \times 10^{-2}$, $p_{\text{bonf}} = 0.2173$ (**Not Significant**, `match=True`).
  - `HWU64` (`1,076`): `77` vs `72`, $p_{\text{exact}} = 7.433 \times 10^{-1}$, $p_{\text{bonf}} = 1.0$ (**Not Significant**, `match=True`).
  - `BANKING77` (`3,080`): `297` vs `160`, $p_{\text{exact}} = 1.463 \times 10^{-10}$, $p_{\text{bonf}} = 4.390 \times 10^{-10}$ (**Significant**, `match=True`).
- **Bootstrap Unit:** `1,000` utterance-level resamples (`seed=202606`) verified appropriate for independent test utterances.
