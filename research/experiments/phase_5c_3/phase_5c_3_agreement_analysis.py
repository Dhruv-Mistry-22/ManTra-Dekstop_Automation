"""Phase 5C.3 Dual-Human Inter-Annotator Agreement Analysis Script.

Computes Cohen's kappa, raw percentage agreement, per-label agreement,
confusion matrices, missing-label counts, and structured entity-span exact/F1
agreement ONLY after Annotator A and Annotator B CSVs are genuinely populated.
Reports 'PENDING' when annotations are incomplete; never fabricates kappa.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Dict, List

from sklearn.metrics import cohen_kappa_score, confusion_matrix

CATEGORICAL_FIELDS = [
    "canonical_intent",
    "entity_type",
    "is_negated",
    "is_ambiguous",
    "is_oos",
    "context_required",
    "is_multi_step",
    "risk_level",
    "expected_execution_disposition",
]


def load_ann_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Phase 5C.3 dual-annotator agreement.")
    parser.add_argument("--ann-a", type=Path, default=Path("research/experiments/phase_5c_3/phase_5c_3_annotator_A.csv"))
    parser.add_argument("--ann-b", type=Path, default=Path("research/experiments/phase_5c_3/phase_5c_3_annotator_B.csv"))
    parser.add_argument("--out", type=Path, default=Path("research/experiments/phase_5c_3/agreement_results.json"))
    args = parser.parse_args()

    rows_a = load_ann_csv(args.ann_a)
    rows_b = load_ann_csv(args.ann_b)
    if len(rows_a) != len(rows_b):
        raise ValueError(f"Row count mismatch: {len(rows_a)} vs {len(rows_b)}")

    missing_a = sum(1 for r in rows_a if not r["canonical_intent"].strip())
    missing_b = sum(1 for r in rows_b if not r["canonical_intent"].strip())
    if missing_a > 0 or missing_b > 0:
        status = {
            "status": "PENDING",
            "total_records": len(rows_a),
            "missing_canonical_intent_A": missing_a,
            "missing_canonical_intent_B": missing_b,
            "message": "Agreement not calculated: human annotations are incomplete/pending.",
        }
        print(json.dumps(status, indent=2))
        return

    report: Dict[str, object] = {"status": "COMPLETED", "total_records": len(rows_a), "categorical_fields": {}}
    cat_out: Dict[str, object] = {}

    for field in CATEGORICAL_FIELDS:
        vals_a = [r[field].strip().lower() for r in rows_a]
        vals_b = [r[field].strip().lower() for r in rows_b]
        miss = sum(1 for a, b in zip(vals_a, vals_b) if not a or not b)
        paired = [(a, b) for a, b in zip(vals_a, vals_b) if a and b]
        if not paired:
            cat_out[field] = {"status": "missing_all", "missing_pairs": miss}
            continue
        pa = [a for a, _ in paired]
        pb = [b for _, b in paired]
        raw_acc = sum(1 for a, b in paired if a == b) / len(paired)
        labels = sorted(set(pa) | set(pb))
        kappa = float(cohen_kappa_score(pa, pb)) if len(labels) > 1 else None
        per_label = {}
        for lbl in labels:
            both = sum(1 for a, b in paired if a == lbl and b == lbl)
            either = sum(1 for a, b in paired if a == lbl or b == lbl)
            per_label[lbl] = round(both / either, 4) if either else 1.0
        cm = confusion_matrix(pa, pb, labels=labels).tolist()
        cat_out[field] = {
            "n_paired": len(paired),
            "missing_pairs": miss,
            "raw_agreement": round(raw_acc, 4),
            "cohens_kappa": round(kappa, 4) if kappa is not None else "undefined_single_class",
            "per_label_jaccard_agreement": per_label,
            "labels": labels,
            "confusion_matrix": cm,
        }

    # Structured entity_value treated separately (normalized exact-match & non-empty subset)
    ent_pairs = [
        (" ".join(r_a["entity_value"].strip().lower().split()), " ".join(r_b["entity_value"].strip().lower().split()))
        for r_a, r_b in zip(rows_a, rows_b)
    ]
    ent_exact = sum(1 for a, b in ent_pairs if a == b) / len(ent_pairs)
    non_empty = [(a, b) for a, b in ent_pairs if a or b]
    ent_nonempty_exact = (sum(1 for a, b in non_empty if a == b) / len(non_empty)) if non_empty else 1.0

    report["categorical_fields"] = cat_out
    report["structured_entity_value"] = {
        "note": "Cohen's kappa is unsuitable for open-vocabulary entity strings; raw exact-match reported instead.",
        "all_records_exact_match": round(ent_exact, 4),
        "non_empty_entity_exact_match": round(ent_nonempty_exact, 4),
        "non_empty_pairs": len(non_empty),
    }

    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
