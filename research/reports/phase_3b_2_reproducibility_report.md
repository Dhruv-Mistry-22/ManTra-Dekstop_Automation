# Phase 3B.2 Reproducibility Report (`v0.2.0-candidate`)

- **Dataset Version:** `0.2.0-candidate` (prior immutable `0.1.0-candidate` preserved at `research/datasets/native_mantra/`)
- **Random Seed:** `202602` (`research/scripts/expand_native_dataset.py`)
- **Generator Script:** `research/scripts/expand_native_dataset.py`
- **Schema Version:** `research/datasets/schemas/native_mantra_v2_schema.json`
- **Split Manifest:** `research/datasets/split_manifests/split_manifest_v2.json`
- **Provenance Manifest:** `research/datasets/provenance/provenance_manifest_v2.json`
- **Encoding & Line Endings:** UTF-8 with explicit `newline="\n"` (`LF`), verified `BYTE_EXACT_LF_MATCH: True` (`\r\n` absent).

## SHA-256 Checksums
- `raw_candidates.jsonl`: `2835845aacbba9f95ecfbed2e704d0ae00f9661a8d4a49f3697c75aa97dfd28f`
- `train.jsonl`: `610cc2218aa3791599395143b3ba46d671d732885cd20d9571fd20dc1784ee5c`
- `dev.jsonl`: `1b69af8b2158ba1bad7dd817c3cee76ab468c55d5d907894780659d634d4c00c`
- `test.jsonl`: `ff2794eec8881fdc34fb2e6b210c288b44d9566a2cb77f40f11b4eb2dce11dee`

## Exact Reproduction Command
```powershell
.\venv\Scripts\python.exe -m research.scripts.expand_native_dataset
```
