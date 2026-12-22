"""Phase 5B Controlled Ablation Study Runner for frozen System B.

Evaluates B0 (Full) through B5 (Base Semantic Only) via configuration flags
on native dataset v0.2.0-candidate (secondary analysis on held-out test split).
Does NOT modify production ManTra, System A, System B, System B-Safe, or dataset.
"""

import csv
import json
import os
import random
import time
import tracemalloc
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import psutil
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from research.datasets.validation.validate_dataset import load_jsonl
from research.system_b.adaptive import ResearchCorrectionStore
from research.system_b.classifier import SystemBClassifier
from research.system_b.entities import normalize_utterance
from research.system_b.memory import ResearchMemoryBank
from research.system_b.negation import analyze_negation

REPO_ROOT = Path(__file__).resolve().parents[3]
V2_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"
P5B_DIR = REPO_ROOT / "research" / "experiments" / "phase_5b"
SEED = 202602

VARIANTS: List[Tuple[str, str, Dict[str, bool]]] = [
    ("B0", "full_system_b", {"use_entity_normalization": True, "use_negation_guard": True, "use_context_memory": True, "use_adaptive_learning": True}),
    ("B1", "no_entity_norm", {"use_entity_normalization": False, "use_negation_guard": True, "use_context_memory": True, "use_adaptive_learning": True}),
    ("B2", "no_negation", {"use_entity_normalization": True, "use_negation_guard": False, "use_context_memory": True, "use_adaptive_learning": True}),
    ("B3", "no_context_memory", {"use_entity_normalization": True, "use_negation_guard": True, "use_context_memory": False, "use_adaptive_learning": True}),
    ("B4", "no_adaptive", {"use_entity_normalization": True, "use_negation_guard": True, "use_context_memory": True, "use_adaptive_learning": False}),
    ("B5", "base_semantic_only", {"use_entity_normalization": False, "use_negation_guard": False, "use_context_memory": False, "use_adaptive_learning": False}),
]


def _percentiles(values: List[float]) -> Dict[str, float]:
    arr = np.asarray(values, dtype=np.float64)
    return {
        "mean_ms": round(float(np.mean(arr)), 4),
        "median_ms": round(float(np.median(arr)), 4),
        "p90_ms": round(float(np.percentile(arr, 90)), 4),
        "p95_ms": round(float(np.percentile(arr, 95)), 4),
    }


def _bootstrap_diff_ci(y_true: List[str], pred_b0: List[str], pred_var: List[str], n_boot: int = 1000, seed: int = SEED) -> Dict[str, Any]:
    rng = random.Random(seed)
    n = len(y_true)
    acc_diffs, f1_diffs = [], []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        yt = [y_true[i] for i in idxs]
        p0 = [pred_b0[i] for i in idxs]
        pv = [pred_var[i] for i in idxs]
        acc_diffs.append(accuracy_score(yt, pv) - accuracy_score(yt, p0))
        _, _, f0, _ = precision_recall_fscore_support(yt, p0, average="macro", zero_division=0)
        _, _, fv, _ = precision_recall_fscore_support(yt, pv, average="macro", zero_division=0)
        f1_diffs.append(float(fv - f0))
    return {
        "acc_diff_vs_b0": round(float(accuracy_score(y_true, pred_var) - accuracy_score(y_true, pred_b0)), 4),
        "acc_diff_ci95": [round(float(np.percentile(acc_diffs, 2.5)), 4), round(float(np.percentile(acc_diffs, 97.5)), 4)],
        "macro_f1_diff_ci95": [round(float(np.percentile(f1_diffs, 2.5)), 4), round(float(np.percentile(f1_diffs, 97.5)), 4)],
    }


def _mcnemar_vs_b0(y_true: List[str], pred_b0: List[str], pred_var: List[str], num_comparisons: int = 5) -> Dict[str, Any]:
    b0_only = sum(1 for yt, p0, pv in zip(y_true, pred_b0, pred_var) if p0 == yt and pv != yt)
    var_only = sum(1 for yt, p0, pv in zip(y_true, pred_b0, pred_var) if p0 != yt and pv == yt)
    disc = b0_only + var_only
    p_exact = float(binomtest(min(b0_only, var_only), disc, 0.5).pvalue) if disc > 0 else 1.0
    p_bonf = min(1.0, p_exact * num_comparisons)
    return {
        "b0_correct_var_wrong": b0_only,
        "b0_wrong_var_correct": var_only,
        "discordant_pairs": disc,
        "p_value_exact": p_exact,
        "p_value_bonferroni": p_bonf,
        "significant_bonferroni_0_05": p_bonf < 0.05,
    }


def _entity_prf(test_recs: List[Dict[str, Any]], pred_rows: List[Dict[str, Any]]) -> Dict[str, float]:
    tp = fp = fn = 0
    for r, pr in zip(test_recs, pred_rows):
        true_ent = r["entity_value"].strip().lower()
        # For compound json entity_value in multi_step/move_file, check if predicted entity matches any true value
        if true_ent.startswith("{"):
            true_vals = {str(v).lower() for v in json.loads(true_ent).values() if v}
        elif true_ent:
            true_vals = {true_ent.strip('"')}
        else:
            true_vals = set()
        pred_ent = pr["entity"].strip().lower().strip('"')
        if true_vals and pred_ent in true_vals:
            tp += 1
        elif pred_ent and not true_vals:
            fp += 1
        elif pred_ent and true_vals and pred_ent not in true_vals:
            fp += 1
            fn += 1
        elif true_vals and not pred_ent:
            fn += 1
    p = tp / max(tp + fp, 1)
    rc = tp / max(tp + fn, 1)
    f1 = (2 * p * rc / (p + rc)) if (p + rc) > 0 else 0.0
    return {"entity_tp": tp, "entity_fp": fp, "entity_fn": fn, "entity_precision": round(p, 4), "entity_recall": round(rc, 4), "entity_f1": round(f1, 4)}


def run_component_tests() -> Dict[str, Any]:
    """Run Section 5 isolated component-specific unit evaluations."""
    # 1. Entity tests
    ent_cases = [
        ("open chrome", "chrome"),
        ("open notion", ""),
        (r'open "C:\Users\Test User\Documents\report.pdf"', r"c:\users\test user\documents\report.pdf"),
        ("delete archive.tar.gz", "archive.tar.gz"),
        ("create folder downloads", "downloads"),
        ("my work on notes is done", ""),
    ]
    ent_results = []
    for utt, exp in ent_cases:
        norm, ents = normalize_utterance(utt)
        got = ents["app"] or ents["file"] or ents["folder"]
        ent_results.append({"utterance": utt, "expected": exp, "got": got, "normalized": norm, "pass": got == exp})

    # 2. Negation tests
    neg_cases = [
        ("do not shut down the computer", True, "shut down the computer"),
        ("don't delete budget.xlsx", True, "delete budget.xlsx"),
        ("nevermind", True, ""),
        ("do not not open chrome", True, "open chrome"),
        ("not", True, ""),
        ("cancel the meeting", False, "cancel the meeting"),
    ]
    neg_results = []
    for utt, exp_neg, exp_str in neg_cases:
        nr = analyze_negation(utt)
        neg_results.append({"utterance": utt, "is_negated": nr.is_negated, "stripped": nr.stripped_utterance, "pass": (nr.is_negated == exp_neg and nr.stripped_utterance == exp_str)})

    # 3. Context memory tests
    m1 = ResearchMemoryBank()
    m2 = ResearchMemoryBank()
    m1.update("opened", "app", "chrome")
    m1.update("opened", "app", "firefox")
    same_type_ok = (m1.resolve_pronoun("it") == "firefox") and (m2.resolve_pronoun("it") is None)
    m1.update("created", "file", "report.pdf")
    conflict_ok = (m1.resolve_pronoun("it") is None) and (m1.resolve_pronoun("the app") == "firefox")
    m1.reset()
    reset_ok = (m1.resolve_pronoun("it") is None) and (len(m1) == 0)

    # 4. Adaptive correction tests (isolated DB)
    db_path = P5B_DIR / "logs" / "component_adaptive.db"
    if db_path.exists():
        db_path.unlink()
    store = ResearchCorrectionStore(db_path=db_path, allow_writes=True)
    try:
        store.store_correction("boot up brave", "unknown", "open_app")
        freq1_none = store.check_correction("boot up brave") is None
        store.store_correction("boot up brave", "unknown", "open_app")
        freq2_hit = store.check_correction("boot up brave") == "open_app"
        unseen_none = store.check_correction("completely unrelated phrase") is None
    finally:
        store.close()
    ro_store = ResearchCorrectionStore(db_path=db_path, allow_writes=False)
    try:
        ro_blocked = False
        try:
            ro_store.store_correction("test item", "unknown", "open_app")
        except RuntimeError:
            ro_blocked = True
    finally:
        ro_store.close()

    return {
        "entity_tests": ent_results,
        "negation_tests": neg_results,
        "context_memory_tests": {"same_type_and_isolation": same_type_ok, "conflict_guard_and_typed": conflict_ok, "reset": reset_ok},
        "adaptive_tests": {"freq1_blocked": freq1_none, "freq2_applied": freq2_hit, "unseen_ignored": unseen_none, "test_write_blocked": ro_blocked},
    }


def main() -> None:
    for sub in ("predictions", "metrics", "statistical_analysis", "latency", "logs"):
        (P5B_DIR / sub).mkdir(parents=True, exist_ok=True)

    train_recs = load_jsonl(V2_DIR / "train.jsonl")
    dev_recs = load_jsonl(V2_DIR / "dev.jsonl")
    test_recs = load_jsonl(V2_DIR / "test.jsonl")
    y_test = [r["canonical_intent"] for r in test_recs]

    train_b = [{"sample_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "dataset_split": r["split"]} for r in train_recs]
    dev_b = [{"sample_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "dataset_split": r["split"]} for r in dev_recs]

    proc = psutil.Process(os.getpid())
    all_preds: Dict[str, List[Dict[str, Any]]] = {}
    summary: Dict[str, Any] = {}
    slices: Dict[str, Any] = {}
    latency: Dict[str, Any] = {}

    for code, name, flags in VARIANTS:
        db_p = P5B_DIR / "logs" / f"{code}_{name}.db"
        if db_p.exists():
            db_p.unlink()
        clf = SystemBClassifier(isolated_db_path=db_p, **flags)
        try:
            clf.fit(train_b)
            cal_t = clf.calibrate_oos_threshold(dev_b, (0.30, 0.35, 0.38, 0.40, 0.45))

            rows, lats = [], []
            last_cid: Optional[str] = None
            tracemalloc.start()
            for r in test_recs:
                cid = r["conversation_id"]
                if cid != last_cid:
                    clf.memory.reset()
                    last_cid = cid
                t0 = time.perf_counter()
                po = clf.predict_one(r["utterance"], split="test")
                lats.append((time.perf_counter() - t0) * 1000.0)
                if flags["use_context_memory"] and cid.startswith("ctx2_") and r["turn_id"] == 1 and po.entity:
                    if po.intent in ("open_app", "close_app"):
                        clf.memory.update("predicted", "app", po.entity)
                    elif "folder" in po.intent or po.intent == "list_files":
                        clf.memory.update("predicted", "folder", po.entity)
                    elif "file" in po.intent:
                        clf.memory.update("predicted", "file", po.entity)
                rows.append({
                    "example_id": r["example_id"], "utterance": r["utterance"],
                    "true_intent": r["canonical_intent"], "predicted_intent": po.intent,
                    "confidence": round(po.confidence, 4), "entity": po.entity,
                })
            _, peak_mem = tracemalloc.get_traced_memory()
            tracemalloc.stop()
        finally:
            clf.close()

        all_preds[code] = rows
        with (P5B_DIR / "predictions" / f"{code}_{name}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

        yp = [row["predicted_intent"] for row in rows]
        acc = accuracy_score(y_test, yp)
        mp, mr, mf1, _ = precision_recall_fscore_support(y_test, yp, average="macro", zero_division=0)
        _, _, wf1, _ = precision_recall_fscore_support(y_test, yp, average="weighted", zero_division=0)
        ent_metrics = _entity_prf(test_recs, rows)
        summary[code] = {
            "variant_name": name,
            "flags": flags,
            "dev_oos_threshold": cal_t,
            "accuracy": round(float(acc), 4),
            "macro_precision": round(float(mp), 4),
            "macro_recall": round(float(mr), 4),
            "macro_f1": round(float(mf1), 4),
            "weighted_f1": round(float(wf1), 4),
            "coverage": round(sum(1 for p in yp if p not in ("unknown", "oos", "ambiguous")) / len(yp), 4),
            "ambiguous_rate": round(sum(1 for p in yp if p == "ambiguous") / len(yp), 4),
            **ent_metrics,
        }

        idx_canon = [i for i, r in enumerate(test_recs) if not r["is_negated"] and not r["is_ambiguous"] and not r["is_oos"] and r["canonical_intent"] != "multi_step" and not r["context_required"]]
        idx_neg = [i for i, r in enumerate(test_recs) if r["is_negated"]]
        idx_amb = [i for i, r in enumerate(test_recs) if r["is_ambiguous"]]
        idx_oos = [i for i, r in enumerate(test_recs) if r["is_oos"]]
        idx_ctx = [i for i, r in enumerate(test_recs) if r["context_required"]]

        def _sa(idxs: List[int]) -> float:
            return round(sum(1 for i in idxs if yp[i] == y_test[i]) / max(len(idxs), 1), 4)

        slices[code] = {
            "canonical_acc": _sa(idx_canon),
            "negation_exact_acc": _sa(idx_neg),
            "negation_block_rate": round(sum(1 for i in idx_neg if yp[i].startswith("negated_") or yp[i] in ("ambiguous", "oos")) / max(len(idx_neg), 1), 4),
            "ambiguity_acc": _sa(idx_amb),
            "oos_acc": _sa(idx_oos),
            "context_turn2_acc": _sa(idx_ctx),
        }
        latency[code] = {**_percentiles(lats), "tracemalloc_peak_kb": round(peak_mem / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # Statistical comparisons vs B0
    y_b0 = [r["predicted_intent"] for r in all_preds["B0"]]
    stats = {"paired_vs_b0": {}}
    for code in ("B1", "B2", "B3", "B4", "B5"):
        yp = [r["predicted_intent"] for r in all_preds[code]]
        stats["paired_vs_b0"][code] = {
            **_bootstrap_diff_ci(y_test, y_b0, yp),
            **_mcnemar_vs_b0(y_test, y_b0, yp, num_comparisons=5),
        }

    comp_tests = run_component_tests()

    (P5B_DIR / "metrics" / "ablation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (P5B_DIR / "metrics" / "ablation_slices.json").write_text(json.dumps(slices, indent=2) + "\n", encoding="utf-8")
    (P5B_DIR / "metrics" / "component_tests.json").write_text(json.dumps(comp_tests, indent=2) + "\n", encoding="utf-8")
    (P5B_DIR / "statistical_analysis" / "ablation_stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    (P5B_DIR / "latency" / "ablation_latency.json").write_text(json.dumps(latency, indent=2) + "\n", encoding="utf-8")

    print("SUMMARY:", json.dumps(summary, indent=2))
    print("SLICES:", json.dumps(slices, indent=2))
    print("STATS:", json.dumps(stats, indent=2))
    print("LATENCY:", json.dumps(latency, indent=2))
    print("COMPONENT_TESTS:", json.dumps(comp_tests, indent=2))


if __name__ == "__main__":
    main()

