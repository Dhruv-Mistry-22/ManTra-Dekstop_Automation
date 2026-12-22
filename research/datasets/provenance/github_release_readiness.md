# GitHub Release Readiness — ManTra Research Dataset

> **Status:** Prepared for future release; **not** yet published or pushed.

## 1. Documentation & Provenance Separation
- **Raw Candidate Data:** `research/datasets/native_mantra/raw_candidates.jsonl` (`annotation_status: "candidate_unreviewed"`).
- **Split Manifests & Checksums:** `research/datasets/split_manifests/split_manifest.json` and `research/datasets/provenance/provenance_manifest.json` (SHA-256 checksums, frozen seed `202601`, generation script version).
- **Synthetic vs. Human-Reviewed Distinction:** All Phase 3B records carry `generation_source: "programmatic_template_v1"` and `annotation_status: "candidate_unreviewed"`. No record is labeled human-validated until independent dual-reviewer adjudication is completed.

## 2. Recommended Licensing & Attribution
- **Native ManTra Benchmark (`native_mantra/`):** Recommended **CC BY 4.0** (or MIT for code + CC BY 4.0 for dataset/documentation) with attribution to the ManTra repository.
- **Public NLU Track (`public_nlu/`):** Excluded from redistribution; users run `research/datasets/public_nlu/acquire_and_preprocess.py` and comply with upstream licenses (CLINC150: CC BY 3.0; HWU64, BANKING77, SLURP: CC BY 4.0).

## 3. Versioning Strategy
- Semantic dataset versioning (`v0.1.0-candidate` for unreviewed programmatic candidate; `v1.0.0` only after dual human annotation and Cohen's $\kappa$ reporting).
- Every release tags the exact `provenance_manifest.json` SHA-256 hashes and frozen System A commit (`869f5f1b8282d63aab0346df16dc4af32179205d`).
