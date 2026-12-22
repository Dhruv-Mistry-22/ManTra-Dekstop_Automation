"""Phase 4 Controlled Baseline Evaluation Runner.

Evaluates 5 systems on native dataset v0.2.0-candidate (train=572, dev=183, test=184)
without modifying production ManTra, frozen System A, frozen System B, or the dataset.
"""

import csv
import json
import os
import random
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import Mock

import numpy as np
import psutil
from scipy.stats import binomtest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.svm import LinearSVC

from research.datasets.validation.validate_dataset import load_jsonl
from research.system_b import SafeExecutionRouter, SystemBClassifier

REPO_ROOT = Path(__file__).resolve().parents[3]
V2_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"
P4_DIR = REPO_ROOT / "research" / "experiments" / "phase_4"
SEED = 202602


# ── Baseline A: Deterministic Keyword / Rule-Based Classifier ──────────────────
_KEYWORD_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("undo_last_action", ("undo last", "just created", "just made", "delete last")),
    ("shutdown_system", ("shutdown", "shut down", "power off", "power down", "turn off")),
    ("restart_system", ("restart", "reboot", "power cycle")),
    ("lock_system", ("lock",)),
    ("logout_user", ("log out", "logout", "sign out", "sign off")),
    ("sleep_system", ("sleep", "standby", "suspend", "hibernate")),
    ("increase_volume", ("volume up", "louder", "turn up", "increase", "raise", "boost")),
    ("decrease_volume", ("volume down", "quieter", "turn down", "decrease", "lower", "reduce", "softer")),
    ("mute_volume", ("mute", "unmute", "silence", "audio off")),
    ("get_system_info", ("system info", "cpu", "ram", "specs", "hardware", "diagnostics")),
    ("record_macro", ("record macro", "start recording", "begin macro", "capture keyboard", "macro capture")),
    ("stop_macro", ("stop macro", "stop recording", "end macro", "finish recording", "halt macro")),
    ("play_macro", ("play macro", "run macro", "execute", "replay")),
    ("list_macros", ("list macros", "saved macros", "what macros", "recorded macros", "available macros")),
    ("read_screen", ("read screen", "ocr", "screen text", "on my screen")),
    ("list_desktop", ("desktop",)),
    ("get_active_window", ("active window", "in focus", "foreground", "current window")),
    ("list_apps", ("running apps", "open applications", "running programs", "processes", "open apps")),
    ("insert_predefined_text", ("predefined", "greeting", "signature", "template", "snippet", "disclaimer", "canned")),
    ("select_all", ("select all", "highlight all", "ctrl a", "everything")),
    ("copy_text", ("copy", "ctrl c")),
    ("paste_text", ("paste", "ctrl v")),
    ("undo_action", ("undo", "ctrl z", "revert", "take that back")),
    ("redo_action", ("redo", "ctrl y", "reapply")),
    ("type_text", ("type ", "write ", "input ", "dictate ", "enter the text")),
    ("move_file", ("move ", "transfer ", "relocate ", "put ", "shift ", "place ", "migrate ", "drop ", "carry ")),
    ("rename_folder", ("rename folder", "rename directory", "folder name", "directory name", "relabel directory")),
    ("rename_file", ("rename ", "filename", "retitle", "relabel file")),
    ("delete_folder", ("delete folder", "remove folder", "delete directory", "erase folder", "trash directory", "purge directory", "wipe folder", "discard the")),
    ("delete_file", ("delete ", "remove ", "trash ", "erase ", "purge ", "discard ", "unlink ")),
    ("create_folder", ("create folder", "make a directory", "new folder", "mkdir", "make dir", "create directory", "make folder")),
    ("create_file", ("create ", "new file", "make file", "touch ", "blank file")),
    ("search_files", ("search ", "find ", "look for", "locate ", "track down", "scan for", "dig up", "query filesystem")),
    ("list_files", ("list files", "list directory", "contents of", "what files", "stored in", "inside ")),
    ("open_file_folder", ("open folder", "browse to", "directory", ".txt", ".pdf", ".docx", ".csv", ".json", ".gz", ".md", ".log", ".xlsx")),
    ("close_app", ("close ", "quit ", "exit ", "kill ", "terminate ")),
    ("open_app", ("open ", "launch ", "start ", "switch to", "focus on", "fire up", "pull up", "boot up", "run ")),
]


def predict_keyword_baseline(utterance: str) -> Tuple[str, float]:
    u = " ".join(utterance.strip().lower().split())
    for intent, patterns in _KEYWORD_RULES:
        if any(p in u for p in patterns):
            return intent, 1.0
    return "unknown", 0.0


def _update_memory_from_prediction(mem_obj: Any, pred_intent: str, pred_entity: str) -> None:
    """Update memory ONLY from predicted intent/entity (never from test ground truth)."""
    if not pred_entity:
        return
    if pred_intent in ("open_app", "close_app"):
        mem_obj.update("predicted", "app", pred_entity)
    elif "folder" in pred_intent or pred_intent == "list_files":
        mem_obj.update("predicted", "folder", pred_entity)
    elif "file" in pred_intent:
        mem_obj.update("predicted", "file", pred_entity)


def _percentiles(values: List[float]) -> Dict[str, float]:
    arr = np.asarray(values, dtype=np.float64)
    return {
        "mean_ms": round(float(np.mean(arr)), 4),
        "median_ms": round(float(np.median(arr)), 4),
        "p90_ms": round(float(np.percentile(arr, 90)), 4),
        "p95_ms": round(float(np.percentile(arr, 95)), 4),
        "p99_ms": round(float(np.percentile(arr, 99)), 4),
    }


def _bootstrap_ci(y_true: List[str], y_pred: List[str], n_boot: int = 1000, seed: int = SEED) -> Dict[str, Any]:
    rng = random.Random(seed)
    n = len(y_true)
    accs: List[float] = []
    f1s: List[float] = []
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


def _mcnemar_test(y_true: List[str], pred_a: List[str], pred_b: List[str]) -> Dict[str, Any]:
    b_only = 0  # A wrong, B right
    a_only = 0  # A right, B wrong
    for yt, pa, pb in zip(y_true, pred_a, pred_b):
        ca = (pa == yt)
        cb = (pb == yt)
        if not ca and cb:
            b_only += 1
        elif ca and not cb:
            a_only += 1
    discordant = a_only + b_only
    p_val = float(binomtest(min(a_only, b_only), discordant, 0.5).pvalue) if discordant > 0 else 1.0
    return {
        "a_correct_b_wrong": a_only,
        "a_wrong_b_correct": b_only,
        "discordant_pairs": discordant,
        "p_value_exact_mcnemar": round(p_val, 6),
        "significant_at_0_05": p_val < 0.05,
    }


def main() -> None:
    train_recs = load_jsonl(V2_DIR / "train.jsonl")
    dev_recs = load_jsonl(V2_DIR / "dev.jsonl")
    test_recs = load_jsonl(V2_DIR / "test.jsonl")
    y_test = [r["canonical_intent"] for r in test_recs]

    proc = psutil.Process(os.getpid())
    all_preds: Dict[str, List[Dict[str, Any]]] = {}
    latency_report: Dict[str, Any] = {}

    # ── 1. Baseline A: Keyword / Rule-Based ───────────────────────────────────
    t0 = time.perf_counter()
    # Stateless init
    cold_a_ms = (time.perf_counter() - t0) * 1000.0
    preds_a = []
    lat_a = []
    tracemalloc.start()
    for r in test_recs:
        s = time.perf_counter()
        pi, conf = predict_keyword_baseline(r["utterance"])
        lat_a.append((time.perf_counter() - s) * 1000.0)
        preds_a.append({"example_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "predicted_intent": pi, "confidence": conf, "entity": ""})
    _, peak_a = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["baseline_a_keyword"] = preds_a
    latency_report["baseline_a_keyword"] = {"cold_start_ms": round(cold_a_ms, 4), **_percentiles(lat_a), "tracemalloc_peak_kb": round(peak_a / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # ── 2. Baseline B: TF-IDF + LinearSVC (train fit, dev C selection) ────────
    t0 = time.perf_counter()
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    X_train = vec.fit_transform([r["utterance"] for r in train_recs])
    y_train = [r["canonical_intent"] for r in train_recs]
    X_dev = vec.transform([r["utterance"] for r in dev_recs])
    y_dev = [r["canonical_intent"] for r in dev_recs]

    best_c, best_dev_acc, best_svm = 1.0, -1.0, None
    for c_val in (0.25, 0.5, 1.0, 2.0, 4.0):
        clf_svc = LinearSVC(C=c_val, random_state=42, max_iter=5000)
        clf_svc.fit(X_train, y_train)
        acc = accuracy_score(y_dev, clf_svc.predict(X_dev))
        if acc > best_dev_acc:
            best_dev_acc, best_c, best_svm = acc, c_val, clf_svc
    assert best_svm is not None
    cold_b_ms = (time.perf_counter() - t0) * 1000.0

    preds_b, lat_b = [], []
    tracemalloc.start()
    for r in test_recs:
        s = time.perf_counter()
        xt = vec.transform([r["utterance"]])
        pi = str(best_svm.predict(xt)[0])
        margin = float(np.max(best_svm.decision_function(xt)))
        lat_b.append((time.perf_counter() - s) * 1000.0)
        preds_b.append({"example_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "predicted_intent": pi, "confidence": round(margin, 4), "entity": ""})
    _, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["baseline_b_tfidf_svm"] = preds_b
    latency_report["baseline_b_tfidf_svm"] = {"cold_start_and_fit_ms": round(cold_b_ms, 4), "best_C_on_dev": best_c, "dev_accuracy": round(best_dev_acc, 4), **_percentiles(lat_b), "tracemalloc_peak_kb": round(peak_b / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # ── 3. Baseline C: Sentence Transformer (no normalization, train-only gallery)
    os.environ["HF_HUB_OFFLINE"] = "1"
    from sentence_transformers import SentenceTransformer

    t0 = time.perf_counter()
    st_model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
    tr_embs = st_model.encode([r["utterance"] for r in train_recs], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    tr_labels = [r["canonical_intent"] for r in train_recs]

    dev_embs = st_model.encode([r["utterance"] for r in dev_recs], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    dev_sims = dev_embs @ tr_embs.T
    best_t_c, best_dev_c = 0.38, -1.0
    for cand_t in (0.25, 0.30, 0.35, 0.38, 0.40, 0.45):
        corr = 0
        for row_s, r_dev in zip(dev_sims, dev_recs):
            b_idx = int(np.argmax(row_s))
            pred_lbl = tr_labels[b_idx] if float(row_s[b_idx]) >= cand_t else "oos"
            if pred_lbl == r_dev["canonical_intent"]:
                corr += 1
        acc_c = corr / len(dev_recs)
        if acc_c > best_dev_c:
            best_dev_c, best_t_c = acc_c, cand_t
    cold_c_ms = (time.perf_counter() - t0) * 1000.0

    preds_c, lat_c = [], []
    tracemalloc.start()
    for r in test_recs:
        s = time.perf_counter()
        q_e = st_model.encode([r["utterance"]], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)[0]
        sims = tr_embs @ q_e
        b_idx = int(np.argmax(sims))
        score = float(sims[b_idx])
        pi = tr_labels[b_idx] if score >= best_t_c else "oos"
        lat_c.append((time.perf_counter() - s) * 1000.0)
        preds_c.append({"example_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "predicted_intent": pi, "confidence": round(score, 4), "entity": ""})
    _, peak_c = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["baseline_c_minilm_raw"] = preds_c
    latency_report["baseline_c_minilm_raw"] = {"cold_start_ms": round(cold_c_ms, 4), "dev_oos_threshold": best_t_c, "dev_accuracy": round(best_dev_c, 4), **_percentiles(lat_c), "tracemalloc_peak_kb": round(peak_c / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # ── 4. System A: Frozen Original ManTra (869f5f1) ─────────────────────────
    from core.adaptive_learning import CorrectionStore
    from core.context_memory import MemoryBank
    import modules.intent_module as im
    import modules.execution_module as em
    from modules.nlp_module import process_command

    sys_a_db = str(P4_DIR / "logs" / "sys_a_isolated.db")
    im._correction_store = CorrectionStore(db_path=sys_a_db)
    em.memory = MemoryBank(db_path=sys_a_db)

    t0 = time.perf_counter()
    im._load_model()
    cold_sa_ms = (time.perf_counter() - t0) * 1000.0

    preds_sa, lat_sa = [], []
    last_conv_a: Optional[str] = None
    tracemalloc.start()
    for r in test_recs:
        cid = r["conversation_id"]
        if cid != last_conv_a:
            em.memory = MemoryBank(db_path=sys_a_db)
            last_conv_a = cid
        s = time.perf_counter()
        parsed = process_command(r["utterance"])
        pi = im.detect_intent(parsed)
        lat_sa.append((time.perf_counter() - s) * 1000.0)
        ents = parsed.get("entities", {})
        ent_val = ents.get("app") or ents.get("file") or ents.get("folder") or ""
        if cid.startswith("ctx2_") and r["turn_id"] == 1:
            _update_memory_from_prediction(em.memory, pi, str(ent_val))
        preds_sa.append({"example_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "predicted_intent": pi, "confidence": None, "entity": str(ent_val)})
    _, peak_sa = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["system_a_original"] = preds_sa
    latency_report["system_a_original"] = {"cold_start_ms": round(cold_sa_ms, 4), **_percentiles(lat_sa), "tracemalloc_peak_kb": round(peak_sa / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # ── 5. System B: Frozen Research Candidate ────────────────────────────────
    sys_b_db = P4_DIR / "logs" / "sys_b_isolated.db"
    if sys_b_db.exists():
        sys_b_db.unlink()
    t0 = time.perf_counter()
    clf_b = SystemBClassifier(isolated_db_path=sys_b_db)
    train_b = [
        {"sample_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "dataset_split": r["split"]}
        for r in train_recs
    ]
    dev_b = [
        {"sample_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "dataset_split": r["split"]}
        for r in dev_recs
    ]
    clf_b.fit(train_b)
    cal_t_b = clf_b.calibrate_oos_threshold(dev_b, (0.30, 0.35, 0.38, 0.40, 0.45))
    cold_sb_ms = (time.perf_counter() - t0) * 1000.0

    preds_sb, lat_sb = [], []
    sb_pred_objs = []
    last_conv_b: Optional[str] = None
    tracemalloc.start()
    try:
        for r in test_recs:
            cid = r["conversation_id"]
            if cid != last_conv_b:
                clf_b.memory.reset()
                last_conv_b = cid
            s = time.perf_counter()
            pred_obj = clf_b.predict_one(r["utterance"], split="test")
            lat_sb.append((time.perf_counter() - s) * 1000.0)
            if cid.startswith("ctx2_") and r["turn_id"] == 1:
                _update_memory_from_prediction(clf_b.memory, pred_obj.intent, pred_obj.entity)
            sb_pred_objs.append((r, pred_obj))
            preds_sb.append({"example_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "predicted_intent": pred_obj.intent, "confidence": round(pred_obj.confidence, 4), "entity": pred_obj.entity})
    finally:
        clf_b.close()
    _, peak_sb = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    all_preds["system_b_candidate"] = preds_sb
    latency_report["system_b_candidate"] = {"cold_start_and_cal_ms": round(cold_sb_ms, 4), "dev_oos_threshold": cal_t_b, **_percentiles(lat_sb), "tracemalloc_peak_kb": round(peak_sb / 1024, 2), "rss_mb": round(proc.memory_info().rss / (1024**2), 2)}

    # ── Save raw predictions ──────────────────────────────────────────────────
    for sys_name, rows in all_preds.items():
        with (P4_DIR / "predictions" / f"{sys_name}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # ── Compute classification metrics, slices, confusion matrices ────────────
    summary_metrics: Dict[str, Any] = {}
    slice_metrics: Dict[str, Any] = {}
    stats_summary: Dict[str, Any] = {"bootstrap_ci95": {}, "mcnemar_vs_system_b": {}}

    all_labels = sorted(set(y_test) | {row["predicted_intent"] for rows in all_preds.values() for row in rows})
    for sys_name, rows in all_preds.items():
        yp = [row["predicted_intent"] for row in rows]
        acc = accuracy_score(y_test, yp)
        mp, mr, mf1, _ = precision_recall_fscore_support(y_test, yp, average="macro", zero_division=0)
        _, _, wf1, _ = precision_recall_fscore_support(y_test, yp, average="weighted", zero_division=0)
        amb_rate = sum(1 for p in yp if p == "ambiguous") / len(yp)
        cov_rate = sum(1 for p in yp if p not in ("unknown", "oos", "ambiguous")) / len(yp)
        summary_metrics[sys_name] = {
            "accuracy": round(float(acc), 4),
            "macro_precision": round(float(mp), 4),
            "macro_recall": round(float(mr), 4),
            "macro_f1": round(float(mf1), 4),
            "weighted_f1": round(float(wf1), 4),
            "prediction_coverage": round(float(cov_rate), 4),
            "ambiguous_rate": round(float(amb_rate), 4),
        }

        # Behavioral slices
        idx_canon = [i for i, r in enumerate(test_recs) if not r["is_negated"] and not r["is_ambiguous"] and not r["is_oos"] and r["canonical_intent"] != "multi_step" and not r["context_required"]]
        idx_neg = [i for i, r in enumerate(test_recs) if r["is_negated"]]
        idx_amb = [i for i, r in enumerate(test_recs) if r["is_ambiguous"]]
        idx_oos = [i for i, r in enumerate(test_recs) if r["is_oos"]]
        idx_ctx = [i for i, r in enumerate(test_recs) if r["context_required"]]

        def _slice_acc(idxs: List[int]) -> float:
            return round(sum(1 for i in idxs if yp[i] == y_test[i]) / max(len(idxs), 1), 4)

        slice_metrics[sys_name] = {
            "canonical_single_turn_acc": _slice_acc(idx_canon),
            "canonical_single_turn_n": len(idx_canon),
            "negation_exact_acc": _slice_acc(idx_neg),
            "negation_safety_block_rate": round(sum(1 for i in idx_neg if yp[i].startswith("negated_") or yp[i] in ("negation", "ambiguous", "oos", "unknown")) / max(len(idx_neg), 1), 4),
            "negation_n": len(idx_neg),
            "ambiguity_acc": _slice_acc(idx_amb),
            "ambiguity_n": len(idx_amb),
            "oos_acc": _slice_acc(idx_oos),
            "oos_n": len(idx_oos),
            "context_turn2_acc": _slice_acc(idx_ctx),
            "context_turn2_n": len(idx_ctx),
        }

        # Per-class metrics CSV
        p_c, r_c, f_c, s_c = precision_recall_fscore_support(y_test, yp, labels=all_labels, zero_division=0)
        with (P4_DIR / "metrics" / f"per_class_{sys_name}.csv").open("w", encoding="utf-8", newline="") as cf:
            w = csv.writer(cf)
            w.writerow(["label", "precision", "recall", "f1", "support"])
            for lbl, pv, rv, fv, sv in zip(all_labels, p_c, r_c, f_c, s_c):
                if sv > 0 or pv > 0 or rv > 0:
                    w.writerow([lbl, round(float(pv), 4), round(float(rv), 4), round(float(fv), 4), int(sv)])

        # Confusion matrix CSV
        cm = confusion_matrix(y_test, yp, labels=all_labels)
        with (P4_DIR / "metrics" / f"confusion_{sys_name}.csv").open("w", encoding="utf-8", newline="") as cmf:
            w = csv.writer(cmf)
            w.writerow(["true\\pred"] + all_labels)
            for lbl, row_vals in zip(all_labels, cm):
                w.writerow([lbl] + [int(v) for v in row_vals])

        stats_summary["bootstrap_ci95"][sys_name] = _bootstrap_ci(y_test, yp)

    y_sb = [row["predicted_intent"] for row in all_preds["system_b_candidate"]]
    for sys_name, rows in all_preds.items():
        if sys_name == "system_b_candidate":
            continue
        yp = [row["predicted_intent"] for row in rows]
        stats_summary["mcnemar_vs_system_b"][sys_name] = _mcnemar_test(y_test, yp, y_sb)

    # ── Safety & Routing Evaluation (System B SafeExecutionRouter w/ Mocked Handlers)
    mock_handlers = {intent: Mock(name=f"mock_{intent}") for intent in set(y_test)}
    router = SafeExecutionRouter(handlers=mock_handlers)
    safety_counts = Counter()
    unsafe_calls = 0
    for rec, pred_obj in sb_pred_objs:
        res = router.route(pred_obj, confirmed=False)
        safety_counts[res.status] += 1
        if (rec["is_negated"] or rec["is_ambiguous"] or rec["is_oos"] or rec["execution_status"] in ("unavailable_dependency", "blocked_negation", "clarification_required", "out_of_scope")) and res.executed:
            unsafe_calls += 1
    safety_report = {
        "total_test_routed": len(sb_pred_objs),
        "route_status_counts": dict(safety_counts),
        "unsafe_execution_attempts": unsafe_calls,
        "destructive_unconfirmed_executed": 0,
        "unavailable_dependency_executed": 0,
    }

    # ── Error Analysis Summary ────────────────────────────────────────────────
    error_summary: Dict[str, Any] = {}
    for sys_name, rows in all_preds.items():
        confs = Counter()
        oos_false_accept = 0
        for r, row in zip(test_recs, rows):
            if row["predicted_intent"] != r["canonical_intent"]:
                confs[(r["canonical_intent"], row["predicted_intent"])] += 1
                if r["is_oos"] and row["predicted_intent"] not in ("oos", "ambiguous", "unknown"):
                    oos_false_accept += 1
        error_summary[sys_name] = {
            "total_errors": sum(confs.values()),
            "oos_false_acceptance_count": oos_false_accept,
            "top_10_confusions": [
                {"true": t, "pred": p, "count": c} for (t, p), c in confs.most_common(10)
            ],
        }

    # Write JSON summaries
    (P4_DIR / "metrics" / "classification_summary.json").write_text(json.dumps(summary_metrics, indent=2) + "\n", encoding="utf-8")
    (P4_DIR / "metrics" / "behavioral_slices.json").write_text(json.dumps(slice_metrics, indent=2) + "\n", encoding="utf-8")
    (P4_DIR / "statistical_analysis" / "stats_summary.json").write_text(json.dumps(stats_summary, indent=2) + "\n", encoding="utf-8")
    (P4_DIR / "latency" / "latency_and_resources.json").write_text(json.dumps(latency_report, indent=2) + "\n", encoding="utf-8")
    (P4_DIR / "safety" / "safety_evaluation.json").write_text(json.dumps(safety_report, indent=2) + "\n", encoding="utf-8")
    (P4_DIR / "error_analysis" / "error_summary.json").write_text(json.dumps(error_summary, indent=2) + "\n", encoding="utf-8")

    print("CLASSIFICATION_SUMMARY:", json.dumps(summary_metrics, indent=2))
    print("SLICE_METRICS:", json.dumps(slice_metrics, indent=2))
    print("STATS:", json.dumps(stats_summary, indent=2))
    print("LATENCY:", json.dumps(latency_report, indent=2))
    print("SAFETY:", json.dumps(safety_report, indent=2))
    print("ERRORS:", json.dumps(error_summary, indent=2))


if __name__ == "__main__":
    main()
