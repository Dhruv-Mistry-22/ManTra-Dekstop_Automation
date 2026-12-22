"""Acquisition and preprocessing script for Track A Public NLU datasets.

Requires `datasets>=2.18.0` (see research/requirements-research.txt).
Does NOT run automatically during Phase 3B; user executes explicitly in a
research environment to fetch datasets from their official sources.
"""

import argparse
import json
from pathlib import Path


def export_clinc150(out_dir: Path) -> None:
    from datasets import load_dataset

    ds = load_dataset("clinc_oos", "plus")
    intent_names = ds["train"].features["intent"].names
    out_path = out_dir / "clinc150.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for split_name in ("train", "validation", "test"):
            for idx, row in enumerate(ds[split_name]):
                label = intent_names[row["intent"]]
                rec = {
                    "dataset_name": "clinc150",
                    "sample_id": f"clinc150_{split_name}_{idx}",
                    "utterance": row["text"],
                    "original_label": label,
                    "original_split": "dev" if split_name == "validation" else split_name,
                    "is_oos": label == "oos",
                    "scenario": None,
                    "action": None,
                    "metadata": {},
                }
                f.write(json.dumps(rec) + "\n")


def export_banking77(out_dir: Path) -> None:
    from datasets import load_dataset

    ds = load_dataset("banking77")
    label_names = ds["train"].features["label"].names
    out_path = out_dir / "banking77.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for split_name in ("train", "test"):
            for idx, row in enumerate(ds[split_name]):
                rec = {
                    "dataset_name": "banking77",
                    "sample_id": f"banking77_{split_name}_{idx}",
                    "utterance": row["text"],
                    "original_label": label_names[row["label"]],
                    "original_split": split_name,
                    "is_oos": False,
                    "scenario": None,
                    "action": None,
                    "metadata": {},
                }
                f.write(json.dumps(rec) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and normalize Track A public NLU datasets.")
    parser.add_argument("--dataset", choices=["clinc150", "banking77"], required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("research/datasets/public"))
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.dataset == "clinc150":
        export_clinc150(args.out_dir)
    elif args.dataset == "banking77":
        export_banking77(args.out_dir)


if __name__ == "__main__":
    main()
