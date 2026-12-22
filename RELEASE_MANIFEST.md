# ManTra Research Release Manifest (`research-release`)

- **Branch Type:** Independent Git orphan branch (`research-release`, no parent commit from `main`)
- **Total Published Files:** `342` (`340` under `research/` + `README.md` + `RELEASE_MANIFEST.md`)
- **Total `research/` Payload Size:** `9.10 MB` (`9,542,642 bytes`)
- **Master Report Included:** `research/MANTRA_COMPLETE_RESEARCH_REPORT.docx` (`Yes`)

## 1. Published Directories & Key Files

- `README.md` — Release documentation, benchmark summary, warnings, and reproduction guide
- `RELEASE_MANIFEST.md` — This inventory, exclusions, licensing decisions, and checksums
- `research/MANTRA_COMPLETE_RESEARCH_REPORT.docx` — Complete consolidated research report (Phases 1–7)
- `research/system_b/` — Isolated System B NLU & router implementation
- `research/system_b_safe/` — 9-layer fail-closed `SafeExecutionRouterV2` candidate
- `research/datasets/` — Native `v0.1.0-candidate` (`299`), `v0.2.0-candidate` (`939`), schemas, split & provenance manifests
- `research/experiments/` — Phases 4, 5A, 5B, 5C, 5C.1–5C.4, and 6 scripts, metrics, raw predictions, and audit reports
- `research/phase_7_final/` — Claim audit, consolidated results, 86-row traceability CSV, 34-artifact hash manifest, limitations register
- `research/tests/` — Complete 62-test `unittest` suite

## 2. Excluded Files & Reasons

| Excluded Category | Count | Reason |
|---|---:|---|
| `__pycache__/` & `*.pyc` | 0 | Python bytecode caches; regenerated at runtime |
| `experiments/*/logs/*.db` | 13 | Temporary 16 KB isolated SQLite runtime logs; recreated by experiment scripts |
| Third-party datasets (`experiments/phase_5c_4/public_data/*` data files) | 8 | Raw/normalized `HWU64`, `CLINC150`, `BANKING77` excluded to respect non-redistribution policy; `LICENSE` / `NLU_EVAL_LICENSE` files preserved and `prepare_public_datasets.py` included |
| Production app (`core/`, `modules/`, `gui/`, `data/mantra_v2.db`, `venv/`) | — | Resides on `main` only; excluded to keep `research-release` strictly research-only |

## 3. Dataset Licensing Decisions

- **Native ManTra (`v0.1.0`, `v0.2.0`, `robustness_challenge_v1`):** Published in full (`candidate_unreviewed` provenance preserved).
- **HWU64 (`CC BY 4.0` / `Apache-2.0`), CLINC150 (`CC BY 3.0`), BANKING77 (`CC BY 4.0`):** Raw/normalized data files withheld; attribution, licenses, SHA-256 checksums, label mappings, and `prepare_public_datasets.py` published.

## 4. Key SHA-256 Checksums

- `research/MANTRA_COMPLETE_RESEARCH_REPORT.docx`: `4d0ef48cdc3530e5b89a59ab93d622fb146345c348ebf8758e964da1753982d7`
- `research/datasets/native_mantra_v2/train.jsonl`: `610cc2218aa3791599395143b3ba46d671d732885cd20d9571fd20dc1784ee5c`
- `research/datasets/native_mantra_v2/dev.jsonl`: `1b69af8b2158ba1bad7dd817c3cee76ab468c55d5d907894780659d634d4c00c`
- `research/datasets/native_mantra_v2/test.jsonl`: `ff2794eec8881fdc34fb2e6b210c288b44d9566a2cb77f40f11b4eb2dce11dee`
- `research/experiments/phase_5c/dataset/robustness_challenge_v1.jsonl`: `753ee8144ffc4a661094849b0cc65f3a1b9ed0174761b43e5ac1781d75f948b0`
- `research/experiments/phase_4/metrics/classification_summary.json`: `56421164c90400bfbdcecc6460f35092f844c4c561a8f0d21d403e4fa268d152`
- `research/experiments/phase_5b/metrics/ablation_summary.json`: `96f7a86e9dc43982a9811d4d70cc94af63a06a7bf5015688b919c773579d147d`
- `research/experiments/phase_6/phase_6_1_track_a_results.json`: `ced788b0bf7fb3e0d975fde3f62421d40bd2fe14637cc014c29c2684f1269961`
- `research/experiments/phase_6/phase_6_1_track_b_results.json`: `e7fb9baf07f676b720ca9b1cf5081e22de08bf5d19fc662358720c8879c7cc4a`
- `research/experiments/phase_6/phase_6_1_track_c_results.json`: `d239f70f5d85a6881ca6764c3a12205c8454ae79f5cb3fd4818d8e701e855a29`
- `research/phase_7_final/phase_7_artifact_hash_manifest.json`: `757b941ec2e4e88093746d92f615bf77caa94a495a70a3960651950b48c210fa`

## 5. Reproduction Entry Points

- `python -m research.scripts.expand_native_dataset`
- `python -m research.experiments.phase_4.run_phase4`
- `python -m research.experiments.phase_5b.run_phase5b`
- `python -m research.experiments.phase_5c.run_phase5c`
- `python -m research.experiments.phase_5c_4.prepare_public_datasets`
- `python -m research.experiments.phase_6.run_phase6_1`
- `python -m unittest discover -s research/tests -p "test_*.py" -v`
