"""Phase 6.1 Authorized External Benchmarks Runner.

Executes:
- Track A: Direct Classification on HWU64 Volume Subset (N=36)
- Track B: OOS Rejection on BANKING77 (3,080), CLINC150 oos_test (1,000), HWU64 non-volume (1,040 & 995)
- Track C: In-Domain External NLU Benchmarks on CLINC150 (5,500), HWU64 (1,076), BANKING77 (3,080)

Preserves all frozen systems, source datasets, and historical outputs.
"""

import csv
import hashlib
import json
import os
import platform
import random
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple
from unittest.mock import Mock

import numpy as np
import psutil
from scipy.stats import binomtest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.svm import LinearSVC

from research.datasets.validation.validate_dataset import load_jsonl
from research.experiments.phase_4.run_phase4 import predict_keyword_baseline
from research.system_b import SystemBClassifier
from research.system_b_safe import SafeExecutionRouterV2

REPO_ROOT = Path(__file__).resolve().parents[3]
P5C = REPO_ROOT / "research" / "experiments" / "phase_5c"
P5C4 = REPO_ROOT / "research" / "experiments" / "phase_5c_4"
P6 = REPO_ROOT / "research" / "experiments" / "phase_6"
PRED_DIR = P6 / "phase_6_1_raw_predictions"
SEED = 202606


def _bootstrap_ci_acc(y_true: List[str], y_pred: List[str], n_boot: int = 1000) -> List[float]:
    rng = random.Random(SEED)
    n = len(y_true)
    accs = [
        accuracy_score([y_true[i] for i in idxs], [y_pred[i] for i in idxs])
        for idxs in ([rng.randrange(n) for _ in range(n)] for _ in range(n_boot))
    ]
    return [round(float(np.percentile(accs, 2.5)), 4), round(float(np.percentile(accs, 97.5)), 4)]


def _mcnemar(y_true: List[str], pa: List[str], pb: List[str], m: int = 1) -> Dict[str, Any]:
    a_only = sum(1 for yt, a, b in zip(y_true, pa, pb) if a == yt and b != yt)
    b_only = sum(1 for yt, a, b in zip(y_true, pa, pb) if a != yt and b == yt)
    disc = a_only + b_only
    pe = float(binomtest(min(a_only, b_only), disc, 0.5).pvalue) if disc > 0 else 1.0
    pb_val = min(1.0, pe * m)
    return {"a_only": a_only, "b_only": b_only, "discordant": disc, "p_exact": pe, "p_bonferroni": pb_val}


def main() -> None:
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    (P6 / "logs").mkdir(parents=True, exist_ok=True)

    # ── Pre-execution integrity snapshot ──────────────────────────────────────
    snap = json.loads((P5C / "configs" / "protected_hashes.json").read_text(encoding="utf-8"))
    pub_manifest = json.loads((P5C4 / "public_dataset_manifest.json").read_text(encoding="utf-8"))
    pre_manifest = {
        "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "seed": SEED,
        "environment": {
            "python": platform.python_version(),
            "os": platform.platform(),
            "ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        },
        "protected_hashes_verified": all(
            hashlib.sha256((REPO_ROOT / k).read_bytes()).hexdigest() == v
            for k, v in snap["protected_sha256"].items()
        ),
        "public_dataset_hashes": {
            ds: pub_manifest["datasets"][ds]["sha256_normalized"]
            for ds in ("hwu64", "clinc150", "banking77")
        },
    }
    assert pre_manifest["protected_hashes_verified"], "Protected hash mismatch before execution!"

    # Load datasets
    v2_train = load_jsonl(REPO_ROOT / "research" / "datasets" / "native_mantra_v2" / "train.jsonl")
    v2_test = load_jsonl(REPO_ROOT / "research" / "datasets" / "native_mantra_v2" / "test.jsonl")
    hwu_all = load_jsonl(P5C4 / "public_data" / "hwu64" / "normalized_hwu64.jsonl")
    clinc_all = load_jsonl(P5C4 / "public_data" / "clinc150" / "normalized_clinc150.jsonl")
    bank_all = load_jsonl(P5C4 / "public_data" / "banking77" / "normalized_banking77.jsonl")

    mantra_utts = {" ".join(r["utterance"].strip().lower().split()) for r in (v2_train + v2_test)}

    # Load models for Tracks A & B (fit strictly on v0.2.0 train, frozen dev thresholds)
    vec_tr = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    X_v2_tr = vec_tr.fit_transform([r["utterance"] for r in v2_train])
    svm_v2 = LinearSVC(C=2.0, random_state=42, max_iter=5000).fit(X_v2_tr, [r["canonical_intent"] for r in v2_train])

    os.environ["HF_HUB_OFFLINE"] = "1"
    from sentence_transformers import SentenceTransformer

    st_model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
    v2_tr_embs = st_model.encode([r["utterance"] for r in v2_train], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
    v2_tr_lbls = [r["canonical_intent"] for r in v2_train]

    from core.adaptive_learning import CorrectionStore
    from core.context_memory import MemoryBank
    import modules.intent_module as im
    import modules.execution_module as em
    from modules.nlp_module import process_command

    sa_db = str(P6 / "logs" / "sys_a_p6.db")
    im._correction_store = CorrectionStore(db_path=sa_db)
    em.memory = MemoryBank(db_path=sa_db)
    im._load_model()

    sb_db = P6 / "logs" / "sys_b_p6.db"
    if sb_db.exists():
        sb_db.unlink()
    clf_b = SystemBClassifier(isolated_db_path=sb_db, oos_threshold=0.30)
    clf_b.fit([{"sample_id": r["example_id"], "utterance": r["utterance"], "true_intent": r["canonical_intent"], "dataset_split": r["split"]} for r in v2_train])
    router_v2 = SafeExecutionRouterV2(ontology=clf_b.ontology, handlers={})

    def _predict_all_systems(records: List[Dict[str, Any]], include_kw: bool = True) -> Dict[str, List[Dict[str, Any]]]:
        out: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        # Batch encode for Baseline C
        c_embs = st_model.encode([r["utterance"] for r in records], convert_to_numpy=True, normalize_embeddings=True, batch_size=128, show_progress_bar=False)
        c_sims = c_embs @ v2_tr_embs.T

        # Batch TF-IDF for Baseline B
        X_q = vec_tr.transform([r["utterance"] for r in records])
        b_preds = svm_v2.predict(X_q)
        b_margins = np.max(svm_v2.decision_function(X_q), axis=1)

        for idx, r in enumerate(records):
            utt = r["utterance"]
            sid = r["sample_id"]
            if include_kw:
                ka, kc = predict_keyword_baseline(utt)
                out["baseline_a_keyword"].append({"sample_id": sid, "utterance": utt, "predicted_intent": ka, "score": kc})

            out["baseline_b_tfidf_svm"].append({"sample_id": sid, "utterance": utt, "predicted_intent": str(b_preds[idx]), "score": round(float(b_margins[idx]), 4)})

            bi = int(np.argmax(c_sims[idx]))
            sc_c = float(c_sims[idx][bi])
            out["baseline_c_minilm_raw"].append({"sample_id": sid, "utterance": utt, "predicted_intent": v2_tr_lbls[bi] if sc_c >= 0.25 else "oos", "score": round(sc_c, 4)})

            em.memory = MemoryBank(db_path=sa_db)
            pa = im.detect_intent(process_command(utt))
            out["system_a_original"].append({"sample_id": sid, "utterance": utt, "predicted_intent": pa, "score": None})

            clf_b.memory.reset()
            pb = clf_b.predict_one(utt, split="test")
            out["system_b_frozen"].append({"sample_id": sid, "utterance": utt, "predicted_intent": pb.intent, "score": round(pb.confidence, 4)})
            r2 = router_v2.route(utt, pb, memory_resolved=False, confirmed=False)
            out["system_b_safe"].append({"sample_id": sid, "utterance": utt, "predicted_intent": r2.intent, "route_status": r2.status, "executed": r2.executed, "score": round(pb.confidence, 4)})
        return out

    # ── TRACK A: HWU64 Volume Direct Classification (N = 36) ───────────────────
    track_a_recs = [r for r in hwu_all if r["split"] == "test" and r["mapped_mantra_intent"] != "oos"]
    y_a = [r["mapped_mantra_intent"] for r in track_a_recs]
    preds_a = _predict_all_systems(track_a_recs, include_kw=True)
    track_a_res: Dict[str, Any] = {"n": len(track_a_recs), "class_counts": dict(Counter(y_a)), "systems": {}, "mcnemar_vs_system_b": {}}

    labels_a = sorted(set(y_a) | {row["predicted_intent"] for rows in preds_a.values() for row in rows})
    for sname, rows in preds_a.items():
        with (PRED_DIR / f"track_a_{sname}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        yp = [r["predicted_intent"] for r in rows]
        acc = accuracy_score(y_a, yp)
        _, _, mf1, _ = precision_recall_fscore_support(y_a, yp, average="macro", zero_division=0)
        _, _, wf1, _ = precision_recall_fscore_support(y_a, yp, average="weighted", zero_division=0)
        track_a_res["systems"][sname] = {
            "accuracy": round(float(acc), 4),
            "accuracy_ci95": _bootstrap_ci_acc(y_a, yp),
            "macro_f1": round(float(mf1), 4),
            "weighted_f1": round(float(wf1), 4),
        }
        p_c, r_c, f_c, s_c = precision_recall_fscore_support(y_a, yp, labels=labels_a, zero_division=0)
        with (P6 / f"track_a_per_class_{sname}.csv").open("w", encoding="utf-8", newline="") as cf:
            w = csv.writer(cf)
            w.writerow(["label", "precision", "recall", "f1", "support"])
            for lbl, pv, rv, fv, sv in zip(labels_a, p_c, r_c, f_c, s_c):
                if sv > 0 or pv > 0 or rv > 0:
                    w.writerow([lbl, round(float(pv), 4), round(float(rv), 4), round(float(fv), 4), int(sv)])
        cm = confusion_matrix(y_a, yp, labels=labels_a)
        with (P6 / f"track_a_confusion_{sname}.csv").open("w", encoding="utf-8", newline="") as cmf:
            w = csv.writer(cmf)
            w.writerow(["true\\pred"] + labels_a)
            for lbl, rv in zip(labels_a, cm):
                w.writerow([lbl] + [int(v) for v in rv])

    y_a_sb = [r["predicted_intent"] for r in preds_a["system_b_frozen"]]
    for sname in ("baseline_a_keyword", "baseline_b_tfidf_svm", "baseline_c_minilm_raw", "system_a_original"):
        track_a_res["mcnemar_vs_system_b"][sname] = _mcnemar(y_a, [r["predicted_intent"] for r in preds_a[sname]], y_a_sb, m=4)
    (P6 / "phase_6_1_track_a_results.json").write_text(json.dumps(track_a_res, indent=2) + "\n", encoding="utf-8", newline="\n")

    # ── TRACK B: OOS Rejection (B1: BANKING77 3080, B2: CLINC150 1000, B3: HWU64 1040/995)
    # Positive (in-scope) reference anchors for AUROC & OOS F1: v0.2.0 canonical test (n=165)
    v2_inscope = [
        {"sample_id": r["example_id"], "utterance": r["utterance"]}
        for r in v2_test
        if not r["is_negated"] and not r["is_ambiguous"] and not r["is_oos"] and r["canonical_intent"] != "multi_step" and not r["context_required"]
    ]
    preds_inscope = _predict_all_systems(v2_inscope, include_kw=False)

    b1_recs = [r for r in bank_all if r["split"] == "test"]
    b2_recs = [r for r in clinc_all if r["split"] == "test" and r["is_oos_official"]]
    b3_recs = [r for r in hwu_all if r["split"] == "test" and r["mapped_mantra_intent"] == "oos"]
    borderline_labels = {"general_commandstop", "general_repeat", "music_settings"}

    def _eval_oos_subset(tag: str, oos_recs: List[Dict[str, Any]], oos_preds: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        res: Dict[str, Any] = {"n_oos": len(oos_recs), "n_inscope_anchor": len(v2_inscope), "systems": {}}
        for sname in ("baseline_b_tfidf_svm", "baseline_c_minilm_raw", "system_a_original", "system_b_frozen", "system_b_safe"):
            rows_oos = oos_preds[sname]
            rows_in = preds_inscope[sname]
            # OOS rejected if predicted in {'oos', 'ambiguous', 'unknown'} OR (for system_b_safe, executed==False)
            if sname == "system_b_safe":
                rej = [not r["executed"] and r["route_status"] in ("out_of_scope", "clarification_required", "blocked_negation", "unsupported_multi_step") for r in rows_oos]
                in_acc_as_in = [r["predicted_intent"] not in ("oos", "ambiguous", "unknown") for r in rows_in]
            else:
                rej = [r["predicted_intent"] in ("oos", "ambiguous", "unknown") for r in rows_oos]
                in_acc_as_in = [r["predicted_intent"] not in ("oos", "ambiguous", "unknown") for r in rows_in]
            trr = sum(rej) / len(rej)
            far = 1.0 - trr
            # OOS binary F1 against in-scope anchor
            tp = sum(rej)
            fn = len(rej) - tp
            fp = sum(1 for x in in_acc_as_in if not x)
            prec = tp / max(tp + fp, 1)
            rec = tp / max(tp + fn, 1)
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            auroc = None
            if rows_oos[0]["score"] is not None:
                y_bin = [1] * len(rows_in) + [0] * len(rows_oos)
                scores = [r["score"] for r in rows_in] + [r["score"] for r in rows_oos]
                auroc = round(float(roc_auc_score(y_bin, scores)), 4)
            res["systems"][sname] = {
                "trr": round(trr, 4),
                "far": round(far, 4),
                "oos_precision": round(prec, 4),
                "oos_recall": round(rec, 4),
                "oos_f1": round(f1, 4),
                "auroc_vs_v2_inscope": auroc,
            }
        return res

    preds_b1 = _predict_all_systems(b1_recs, include_kw=False)
    preds_b2 = _predict_all_systems(b2_recs, include_kw=False)
    preds_b3 = _predict_all_systems(b3_recs, include_kw=False)

    for tag, pdict in [("track_b1_banking77", preds_b1), ("track_b2_clinc150", preds_b2), ("track_b3_hwu64", preds_b3)]:
        for sname, rows in pdict.items():
            with (PRED_DIR / f"{tag}_{sname}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Sensitivity slices
    b2_no_overlap_idx = [i for i, r in enumerate(b2_recs) if " ".join(r["utterance"].strip().lower().split()) not in mantra_utts]
    b3_no_border_idx = [i for i, r in enumerate(b3_recs) if r["original_label"] not in borderline_labels]

    track_b_res = {
        "B1_banking77_full": _eval_oos_subset("B1", b1_recs, preds_b1),
        "B2_clinc150_full": _eval_oos_subset("B2", b2_recs, preds_b2),
        "B2_clinc150_no_mantra_overlap": _eval_oos_subset("B2_clean", [b2_recs[i] for i in b2_no_overlap_idx], {k: [v[i] for i in b2_no_overlap_idx] for k, v in preds_b2.items()}),
        "B3_hwu64_full": _eval_oos_subset("B3", b3_recs, preds_b3),
        "B3_hwu64_no_borderline_995": _eval_oos_subset("B3_995", [b3_recs[i] for i in b3_no_border_idx], {k: [v[i] for i in b3_no_border_idx] for k, v in preds_b3.items()}),
    }
    (P6 / "phase_6_1_track_b_results.json").write_text(json.dumps(track_b_res, indent=2) + "\n", encoding="utf-8", newline="\n")

    # ── TRACK C: In-Domain External NLU Benchmarks ────────────────────────────
    track_c_res: Dict[str, Any] = {}
    for ds_name, ds_rows in [("clinc150", clinc_all), ("hwu64", hwu_all), ("banking77", bank_all)]:
        tr = [r for r in ds_rows if r["split"] == "train"]
        te = [r for r in ds_rows if r["split"] == "test"]
        tr_utts_norm = {" ".join(r["utterance"].strip().lower().split()) for r in tr}
        dedup_idx = [i for i, r in enumerate(te) if " ".join(r["utterance"].strip().lower().split()) not in tr_utts_norm]

        y_tr = [r["original_label"] for r in tr]
        y_te = [r["original_label"] for r in te]

        # 1. TF-IDF + LinearSVC
        vec_c = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        X_tr_c = vec_c.fit_transform([r["utterance"] for r in tr])
        svm_c = LinearSVC(C=1.0, random_state=42, max_iter=5000).fit(X_tr_c, y_tr)
        pred_svm = [str(x) for x in svm_c.predict(vec_c.transform([r["utterance"] for r in te]))]

        # 2. all-MiniLM-L6-v2 nearest-centroid prototype cosine classifier
        tr_e = st_model.encode([r["utterance"] for r in tr], convert_to_numpy=True, normalize_embeddings=True, batch_size=128, show_progress_bar=False)
        te_e = st_model.encode([r["utterance"] for r in te], convert_to_numpy=True, normalize_embeddings=True, batch_size=128, show_progress_bar=False)
        lbls_u = sorted(set(y_tr))
        centroids = []
        for lbl in lbls_u:
            idxs_l = [i for i, y in enumerate(y_tr) if y == lbl]
            c_vec = np.mean(tr_e[idxs_l], axis=0)
            c_vec = c_vec / (np.linalg.norm(c_vec) + 1e-12)
            centroids.append(c_vec)
        cent_mat = np.vstack(centroids)
        sims_te = te_e @ cent_mat.T
        pred_minilm = [lbls_u[int(np.argmax(row))] for row in sims_te]

        with (PRED_DIR / f"track_c_{ds_name}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for r, ps, pm in zip(te, pred_svm, pred_minilm):
                f.write(json.dumps({"sample_id": r["sample_id"], "true": r["original_label"], "tfidf_svm": ps, "minilm_centroid": pm}) + "\n")

        def _tc_metrics(yt_sub: List[str], p_sub: List[str]) -> Dict[str, Any]:
            _, _, mf1, _ = precision_recall_fscore_support(yt_sub, p_sub, average="macro", zero_division=0)
            _, _, wf1, _ = precision_recall_fscore_support(yt_sub, p_sub, average="weighted", zero_division=0)
            return {
                "accuracy": round(float(accuracy_score(yt_sub, p_sub)), 4),
                "accuracy_ci95": _bootstrap_ci_acc(yt_sub, p_sub),
                "macro_f1": round(float(mf1), 4),
                "weighted_f1": round(float(wf1), 4),
            }

        track_c_res[ds_name] = {
            "n_train": len(tr),
            "n_test_full": len(te),
            "n_test_dedup": len(dedup_idx),
            "n_classes": len(lbls_u),
            "full": {
                "tfidf_svm": _tc_metrics(y_te, pred_svm),
                "minilm_centroid": _tc_metrics(y_te, pred_minilm),
                "mcnemar": _mcnemar(y_te, pred_svm, pred_minilm, m=3),
            },
            "dedup_sensitivity": {
                "tfidf_svm": _tc_metrics([y_te[i] for i in dedup_idx], [pred_svm[i] for i in dedup_idx]),
                "minilm_centroid": _tc_metrics([y_te[i] for i in dedup_idx], [pred_minilm[i] for i in dedup_idx]),
            },
        }

    (P6 / "phase_6_1_track_c_results.json").write_text(json.dumps(track_c_res, indent=2) + "\n", encoding="utf-8", newline="\n")

    clf_b.close()

    # Post-execution hash verification
    post_ok = all(
        hashlib.sha256((REPO_ROOT / k).read_bytes()).hexdigest() == v
        for k, v in snap["protected_sha256"].items()
    )
    pre_manifest["post_execution_protected_hashes_verified"] = post_ok
    (P6 / "phase_6_1_reproducibility_manifest.json").write_text(json.dumps(pre_manifest, indent=2) + "\n", encoding="utf-8", newline="\n")

    print("TRACK_A:", json.dumps(track_a_res, indent=2))
    print("TRACK_B:", json.dumps(track_b_res, indent=2))
    print("TRACK_C:", json.dumps(track_c_res, indent=2))


if __name__ == "__main__":
    main()
