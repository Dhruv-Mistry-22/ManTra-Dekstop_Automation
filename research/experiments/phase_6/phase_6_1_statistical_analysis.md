# Phase 6.1 Statistical Analysis

## 1. Track A (`N = 36`, Exploratory)
- Paired exact McNemar's tests vs. `system_b_frozen` (`m = 4` Bonferroni):
  - `baseline_a_keyword`, `baseline_b_tfidf_svm`, `baseline_c_minilm_raw`: `5` vs `5` discordant → $p_{\text{exact}} = 1.0$, $p_{\text{bonf}} = 1.0$.
  - `system_a_original`: `3` vs `0` discordant → $p_{\text{exact}} = 0.25$, $p_{\text{bonf}} = 1.0$.
- **Conclusion:** Sample size `N = 36` has insufficient statistical power to separate systems on Track A.

## 2. Track C (In-Domain External NLU, `m = 3` Bonferroni)
- **CLINC150 (`5,500`):** `TF-IDF+SVM` (`0.7647`) vs `MiniLM Centroid` (`0.7569`), `295` vs `252` discordant → $p_{\text{exact}} = 0.0724$, $p_{\text{bonf}} = 0.2173$ (**Not Significant**).
- **HWU64 (`1,076`):** `TF-IDF+SVM` (`0.8634`) vs `MiniLM Centroid` (`0.8587`), `77` vs `72` discordant → $p_{\text{exact}} = 0.7433$, $p_{\text{bonf}} = 1.0$ (**Not Significant**).
- **BANKING77 (`3,080`):** `TF-IDF+SVM` (`0.8938`) vs `MiniLM Centroid` (`0.8494`), `297` vs `160` discordant → $p_{\text{exact}} = 1.46 \times 10^{-10}$, $p_{\text{bonf}} = 4.39 \times 10^{-10}$ (**Significant**; expected because 10,003 supervised banking training utterances favor discriminative linear margins over unweighted frozen MiniLM centroids).
