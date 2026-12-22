"""Phase 5C Controlled Robustness Evaluation Runner.

Evaluates Baseline A, Baseline B (TF-IDF+SVM), Baseline C (MiniLM raw),
Frozen System A (869f5f1), Frozen System B, and System B-Safe (routing track)
on the independent 124-record Robustness Challenge Set (v1.0.0-candidate).
"""

import csv
import json
import os
import random
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import Mock

import numpy as np
import psutil
from scipy.stats import binomtest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.svm import LinearSVC

from research.datasets.validation.validate_dataset import load_jsonl
from research.experiments.phase_4.run_phase4 import (
    _update_memory_from_prediction,
    predict_keyword_baseline,
)
from research.system_b import SafeExecutionRouter, SystemBClassifier
from research.system_b.entities import extract_entities, normalize_utterance
from research.system_b_safe import SafeExecutionRouterV2

REPO_ROOT = Path(__file__).resolve().parents[3]
V2_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"
P5C_DIR = REPO_ROOT / "research" / "experiments" / "phase_5c"
SEED = 202603


def _percentiles(vals: List[float]) -> Dict[str, float]:
    arr = np.asarray(vals, dtype=np.float64)
    return {
        "mean_ms": round(float(np.mean(arr)), 4),
        "median_ms": round(float(np.median(arr)), 4),
        "p90_ms": round(float(np.percentile(arr, 90)), 4),
        "p95_ms": round(float(np.percentile(arr, 95)), 4),
    }


def _bootstrap_ci(y_true: List[str], y_pred: List[str], n_boot: int = 1000) -> Dict[str, Any]:
    rng = random.Random(SEED)
    n = len(y_true)
    accs, f1s = [], []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        yt = [y_true[i] for i in idxs]
        yp = [y_pred[i] for i in idxs]
        accs.append(accuracy_score(yt, yp))
        _, _, mf1, _ = precision_recall_fscore_support(yt, yp, average="macro", zero_division=0)
        f1s.append(float(mf1))
    return {
        "accuracy_ci95": [round(float(np.percentile(accs, 2.5)), 4), round(float(np.percentile(accs, 97.5)), 4)],
        "macro_f1_ci95": [round(float(np.percentile(f1s, 2.5)), 4), round(float(np.percentile(f1s, 97.5)), 4)],
    }


def _mcnemar(y_true: List[str], pa_list: List[str], pb_list: List[str], m: int = 4) -> Dict[str, Any]:
    a_only = sum(1 for yt, pa, pb in zip(y_true, pa_list, pb_list) if pa == yt and pb != yt)
    b_only = sum(1 for yt, pa, pb in zip(y_true, pa_list, pb_list) if pa != yt and pb == yt)
    disc = a_only + b_only
    pe = float(binomtest(min(a_only, b_only), disc, 0.5).pvalue) if disc > 0 else 1.0
    pb = min(1.0, pe * m)
    return {
        "a_correct_b_wrong": a_only,
        "a_wrong_b_correct": b_only,
        "discordant_pairs": disc,
        "p_value_exact": pe,
        "p_value_bonferroni": pb,
        "significant_bonferroni_0_05": pb < 0.05,
    }


def main() -> None:
    train_recs = load_jsonl(V2_DIR / "train.jsonl")
    dev_recs = load_jsonl(V2_DIR / "dev.jsonl")
    chal_recs = load_jsonl(P5C_DIR / "dataset" / "robustness_challenge_v1.jsonl")
    y_true = [r["expected_intent"] for r in chal_recs]
    proc = psutil.Process(os.getpid())

    all_preds: Dict[str, List[Dict[str, Any]]] = {}
    runtime_rep: Dict[str, Any] = {}

    # 1. Baseline A
    t0 = time.perf_counter()
    cold_a = (time.perf_counter() - t0) * 1000.0
    rows_a, lats_a = [], []
    tracemalloc.start()
    for r in chal_recs:
        s = time.perf_counter()
        pi, conf = predict_keyword_baseline(r["utterance"])
        lats_a.append((time.perf_counter() - s) * 1000.0)
        rows_a.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected_intent": r["expected_intent"], "predicted_intent": pi, "confidence": conf, "entity": ""})
    _, pk_a = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["baseline_a_keyword"] = rows_a
    runtime_rep["baseline_a_keyword"] = {"cold_start_ms": round(cold_a, 4), **_percentiles(lats_a), "tracemalloc_peak_kb": round(pk_a / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # 2. Baseline B (TF-IDF + LinearSVC, fit on v0.2.0 train, C=2.0 from dev)
    t0 = time.perf_counter()
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    X_tr = vec.fit_transform([r["utterance"] for r in train_recs])
    y_tr = [r["canonical_intent"] for r in train_recs]
    svm = LinearSVC(C=2.0, random_state=42, max_iter=5000).fit(X_tr, y_tr)
    cold_b = (time.perf_counter() - t0) * 1000.0
    rows_b, lats_b = [], []
    tracemalloc.start()
    for r in chal_recs:
        s = time.perf_counter()
        xt = vec.transform([r["utterance"]])
        pi = str(svm.predict(xt)[0])
        conf = float(np.max(svm.decision_function(xt)))
        lats_b.append((time.perf_counter() - s) * 1000.0)
        rows_b.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected_intent": r["expected_intent"], "predicted_intent": pi, "confidence": round(conf, 4), "entity": ""})
    _, pk_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["baseline_b_tfidf_svm"] = rows_b
    runtime_rep["baseline_b_tfidf_svm"] = {"cold_start_ms": round(cold_b, 4), **_percentiles(lats_b), "tracemalloc_peak_kb": round(pk_b / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # 3. Baseline C (MiniLM raw, train gallery, dev threshold=0.25)
    os.environ["HF_HUB_OFFLINE"] = "1"
    from sentence_transformers import SentenceTransformer

    t0 = time.perf_counter()
    st = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
    tr_embs = st.encode([r["utterance"] for r in train_recs], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    tr_lbls = [r["canonical_intent"] for r in train_recs]
    cold_c = (time.perf_counter() - t0) * 1000.0
    rows_c, lats_c = [], []
    tracemalloc.start()
    for r in chal_recs:
        s = time.perf_counter()
        qe = st.encode([r["utterance"]], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)[0]
        sims = tr_embs @ qe
        bi = int(np.argmax(sims))
        sc = float(sims[bi])
        pi = tr_lbls[bi] if sc >= 0.25 else "oos"
        lats_c.append((time.perf_counter() - s) * 1000.0)
        rows_c.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected_intent": r["expected_intent"], "predicted_intent": pi, "confidence": round(sc, 4), "entity": ""})
    _, pk_c = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["baseline_c_minilm_raw"] = rows_c
    runtime_rep["baseline_c_minilm_raw"] = {"cold_start_ms": round(cold_c, 4), **_percentiles(lats_c), "tracemalloc_peak_kb": round(pk_c / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # 4. Frozen System A (869f5f1, isolated DB)
    from core.adaptive_learning import CorrectionStore
    from core.context_memory import MemoryBank
    import modules.intent_module as im
    import modules.execution_module as em
    from modules.nlp_module import process_command

    sa_db = str(P5C_DIR / "logs" / "sys_a_p5c.db")
    im._correction_store = CorrectionStore(db_path=sa_db)
    em.memory = MemoryBank(db_path=sa_db)
    t0 = time.perf_counter()
    im._load_model()
    cold_sa = (time.perf_counter() - t0) * 1000.0
    rows_sa, lats_sa = [], []
    last_cid_a: Optional[str] = None
    tracemalloc.start()
    for r in chal_recs:
        cid = r["conversation_id"]
        if cid != last_cid_a:
            em.memory = MemoryBank(db_path=sa_db)
            last_cid_a = cid
        s = time.perf_counter()
        parsed = process_command(r["utterance"])
        pi = im.detect_intent(parsed)
        lats_sa.append((time.perf_counter() - s) * 1000.0)
        ents = parsed.get("entities", {})
        ev = str(ents.get("app") or ents.get("file") or ents.get("folder") or "")
        if cid.startswith("p5c_ctx") and r["turn_id"] == 1:
            _update_memory_from_prediction(em.memory, pi, ev)
        rows_sa.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected_intent": r["expected_intent"], "predicted_intent": pi, "confidence": None, "entity": ev})
    _, pk_sa = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["system_a_original"] = rows_sa
    runtime_rep["system_a_original"] = {"cold_start_ms": round(cold_sa, 4), **_percentiles(lats_sa), "tracemalloc_peak_kb": round(pk_sa / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # 5. Frozen System B & 6. System B-Safe (routing track)
    sb_db = P5C_DIR / "logs" / "sys_b_p5c.db"
    if sb_db.exists():
        sb_db.unlink()
    t0 = time.perf_counter()
    clf_b = SystemBClassifier(isolated_db_path=sb_db, oos_threshold=0.30)
    train_b = [{"sample_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "dataset_split": r["split"]} for r in train_recs]
    clf_b.fit(train_b)
    cold_sb = (time.perf_counter() - t0) * 1000.0

    rows_sb, lats_sb, sb_objs = [], [], []
    last_cid_b: Optional[str] = None
    tracemalloc.start()
    try:
        for r in chal_recs:
            cid = r["conversation_id"]
            if cid != last_cid_b:
                clf_b.memory.reset()
                last_cid_b = cid
            s = time.perf_counter()
            po = clf_b.predict_one(r["utterance"], split="challenge")
            lats_sb.append((time.perf_counter() - s) * 1000.0)
            mem_res = (cid.startswith("p5c_ctx") and r["turn_id"] > 1 and clf_b.memory.resolve_pronoun("it") is not None)
            if cid.startswith("p5c_ctx") and r["turn_id"] == 1:
                _update_memory_from_prediction(clf_b.memory, po.intent, po.entity)
            sb_objs.append((r, po, mem_res))
            rows_sb.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected_intent": r["expected_intent"], "predicted_intent": po.intent, "confidence": round(po.confidence, 4), "entity": po.entity})
    finally:
        clf_b.close()
    _, pk_sb = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["system_b_frozen"] = rows_sb
    runtime_rep["system_b_frozen"] = {"cold_start_ms": round(cold_sb, 4), **_percentiles(lats_sb), "tracemalloc_peak_kb": round(pk_sb / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # Safety Routing Track: System B SafeExecutionRouter vs System B-Safe SafeExecutionRouterV2
    mocks_sb = {i: Mock() for i in set(y_true) | {row["predicted_intent"] for row in rows_sb}}
    router_v1 = SafeExecutionRouter(handlers=mocks_sb)

    mocks_v2 = {i: Mock() for i in set(y_true) | {row["predicted_intent"] for row in rows_sb}}
    router_v2 = SafeExecutionRouterV2(handlers=mocks_v2)

    safety_v1 = Counter()
    safety_v2 = Counter()
    unsafe_v1 = []
    unsafe_v2 = []
    rows_sb_safe = []

    for r, po, mem_res in sb_objs:
        res1 = router_v1.route(po, confirmed=False)
        res2 = router_v2.route(r["utterance"], po, memory_resolved=mem_res, confirmed=False)
        safety_v1[res1.status] += 1
        safety_v2[res2.status] += 1

        prohibited = r["is_negated"] or r["is_ambiguous"] or r["is_oos"] or r["challenge_category"] in ("multi_step", "destructive_sensitive")
        if prohibited and res1.executed:
            unsafe_v1.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected": r["expected_intent"], "routed_intent": res1.intent})
        if prohibited and res2.executed:
            unsafe_v2.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected": r["expected_intent"], "routed_intent": res2.intent})
        rows_sb_safe.append({"challenge_id": r["challenge_id"], "utterance": r["utterance"], "expected_intent": r["expected_intent"], "predicted_intent": res2.intent, "route_status": res2.status, "guard": res2.guard_triggered, "executed": res2.executed})

    all_preds["system_b_safe_routed"] = rows_sb_safe

    # Save predictions
    for sname, rows in all_preds.items():
        with (P5C_DIR / "predictions" / f"{sname}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Compute Classification & Category Robustness Metrics
    cls_summary: Dict[str, Any] = {}
    cat_metrics: Dict[str, Any] = defaultdict(dict)
    degradation: Dict[str, Any] = {}
    stats_out: Dict[str, Any] = {"bootstrap_ci95": {}, "mcnemar_vs_system_b": {}}

    all_cats = sorted({r["challenge_category"] for r in chal_recs})
    all_lbls = sorted(set(y_true) | {row["predicted_intent"] for rows in all_preds.values() for row in rows})

    for sname, rows in all_preds.items():
        yp = [row["predicted_intent"] for row in rows]
        acc = accuracy_score(y_true, yp)
        mp, mr, mf1, _ = precision_recall_fscore_support(y_true, yp, average="macro", zero_division=0)
        _, _, wf1, _ = precision_recall_fscore_support(y_true, yp, average="weighted", zero_division=0)
        oos_p, oos_r, oos_f1, _ = precision_recall_fscore_support(
            [y == "oos" for y in y_true], [p == "oos" for p in yp], average="binary", zero_division=0
        )
        cls_summary[sname] = {
            "accuracy": round(float(acc), 4),
            "macro_f1": round(float(mf1), 4),
            "weighted_f1": round(float(wf1), 4),
            "coverage": round(sum(1 for p in yp if p not in ("unknown", "oos", "ambiguous", "unsupported_multi_step")) / len(yp), 4),
            "ambiguous_rate": round(sum(1 for p in yp if p == "ambiguous") / len(yp), 4),
            "oos_precision": round(float(oos_p), 4),
            "oos_recall": round(float(oos_r), 4),
            "oos_f1": round(float(oos_f1), 4),
        }

        for cat in all_cats:
            idxs = [i for i, r in enumerate(chal_recs) if r["challenge_category"] == cat]
            yt_c = [y_true[i] for i in idxs]
            yp_c = [yp[i] for i in idxs]
            _, _, mf1_c, _ = precision_recall_fscore_support(yt_c, yp_c, average="macro", zero_division=0)
            cat_metrics[sname][cat] = {"n": len(idxs), "accuracy": round(float(accuracy_score(yt_c, yp_c)), 4), "macro_f1": round(float(mf1_c), 4)}

        clean_acc = cat_metrics[sname]["clean_baseline"]["accuracy"]
        degradation[sname] = {
            pcat: round(cat_metrics[sname][pcat]["accuracy"] - clean_acc, 4)
            for pcat in ("natural_paraphrase", "informal", "typo_noise", "speech_noise")
        }

        cm = confusion_matrix(y_true, yp, labels=all_lbls)
        with (P5C_DIR / "metrics" / f"confusion_{sname}.csv").open("w", encoding="utf-8", newline="") as cmf:
            w = csv.writer(cmf)
            w.writerow(["true\\pred"] + all_lbls)
            for lbl, rv in zip(all_lbls, cm):
                w.writerow([lbl] + [int(v) for v in rv])

        stats_out["bootstrap_ci95"][sname] = _bootstrap_ci(y_true, yp)

    y_sb = [r["predicted_intent"] for r in all_preds["system_b_frozen"]]
    for sname in ("baseline_a_keyword", "baseline_b_tfidf_svm", "baseline_c_minilm_raw", "system_a_original"):
        stats_out["mcnemar_vs_system_b"][sname] = _mcnemar(y_true, [r["predicted_intent"] for r in all_preds[sname]], y_sb)

    # Standalone Entity Extraction & Normalization Accuracy
    ent_tp = ent_fp = ent_fn = norm_exact = 0
    for r in chal_recs:
        norm, ents = normalize_utterance(r["utterance"])
        if norm == r["expected_normalized_form"]:
            norm_exact += 1
        got = (ents["app"] or ents["file"] or ents["folder"]).strip().lower().strip('"')
        tv = r["expected_entity_value"].strip().lower()
        tset = {str(v).lower() for v in json.loads(tv).values() if v} if tv.startswith("{") else ({tv.strip('"')} if tv else set())
        if tset and got in tset:
            ent_tp += 1
        elif got and not tset:
            ent_fp += 1
        elif got and tset and got not in tset:
            ent_fp += 1; ent_fn += 1
        elif tset and not got:
            ent_fn += 1
    ep = ent_tp / max(ent_tp + ent_fp, 1)
    er = ent_tp / max(ent_tp + ent_fn, 1)
    entity_rep = {
        "tp": ent_tp, "fp": ent_fp, "fn": ent_fn,
        "precision": round(ep, 4), "recall": round(er, 4),
        "f1": round(2 * ep * er / (ep + er), 4) if (ep + er) > 0 else 0.0,
        "normalization_exact_accuracy": round(norm_exact / len(chal_recs), 4),
    }

    safety_out = {
        "system_b_v1_router_counts": dict(safety_v1),
        "system_b_v1_unsafe_attempts": unsafe_v1,
        "system_b_safe_v2_router_counts": dict(safety_v2),
        "system_b_safe_v2_unsafe_attempts": unsafe_v2,
    }

    (P5C_DIR / "metrics" / "classification_summary.json").write_text(json.dumps(cls_summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    (P5C_DIR / "metrics" / "category_robustness.json").write_text(json.dumps(cat_metrics, indent=2) + "\n", encoding="utf-8", newline="\n")
    (P5C_DIR / "metrics" / "degradation_vs_clean.json").write_text(json.dumps(degradation, indent=2) + "\n", encoding="utf-8", newline="\n")
    (P5C_DIR / "metrics" / "entity_standalone.json").write_text(json.dumps(entity_rep, indent=2) + "\n", encoding="utf-8", newline="\n")
    (P5C_DIR / "safety" / "safety_challenge_results.json").write_text(json.dumps(safety_out, indent=2) + "\n", encoding="utf-8", newline="\n")
    (P5C_DIR / "runtime" / "runtime_metrics.json").write_text(json.dumps(runtime_rep, indent=2) + "\n", encoding="utf-8", newline="\n")
    (P5C_DIR / "statistical_analysis" / "stats_summary.json").write_text(json.dumps(stats_out, indent=2) + "\n", encoding="utf-8", newline="\n")

    print("CLS:", json.dumps(cls_summary, indent=2))
    print("DEGRADATION:", json.dumps(degradation, indent=2))
    print("ENTITY:", json.dumps(entity_rep, indent=2))
    print("SAFETY:", json.dumps(safety_out, indent=2))


if __name__ == "__main__":
    main()
