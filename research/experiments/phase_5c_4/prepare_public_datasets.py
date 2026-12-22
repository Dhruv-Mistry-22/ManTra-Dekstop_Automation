"""Reproducible Phase 5C.4 public dataset preparation & overlap audit script.

Downloads (if not present) and normalizes official splits for:
1. HWU64 (xliuhw/NLU-Evaluation-Data KFold_1 via alexa/dialoglue)
2. CLINC150 (clinc/oos-eval data_full.json)
3. BANKING77 (PolyAI-LDN/task-specific-datasets banking_data)

Generates public_dataset_manifest.json, label_mapping_*.json, and overlap stats
without redistributing raw datasets outside research/experiments/phase_5c_4/public_data/.
"""

import csv
import hashlib
import io
import json
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from research.datasets.validation.validate_dataset import load_jsonl

P5C4 = Path(__file__).resolve().parent
PUB = P5C4 / "public_data"

HWU64_INTENTS = [
    "alarm_query", "alarm_remove", "alarm_set", "audio_volume_down", "audio_volume_mute",
    "audio_volume_up", "calendar_query", "calendar_remove", "calendar_set", "cooking_recipe",
    "datetime_convert", "datetime_query", "email_addcontact", "email_query", "email_querycontact",
    "email_sendemail", "general_affirm", "general_commandstop", "general_confirm",
    "general_dontcare", "general_explain", "general_joke", "general_negate", "general_praise",
    "general_quirky", "general_repeat", "iot_cleaning", "iot_coffee", "iot_hue_lightchange",
    "iot_hue_lightdim", "iot_hue_lightoff", "iot_hue_lighton", "iot_hue_lightup",
    "iot_wemo_off", "iot_wemo_on", "lists_createoradd", "lists_query", "lists_remove",
    "music_likeness", "music_query", "music_settings", "news_query", "play_audiobook",
    "play_game", "play_music", "play_podcasts", "play_radio", "qa_currency", "qa_definition",
    "qa_factoid", "qa_maths", "qa_stock", "recommendation_events", "recommendation_locations",
    "recommendation_movies", "social_post", "social_query", "takeaway_order", "takeaway_query",
    "transport_query", "transport_taxi", "transport_ticket", "transport_traffic", "weather_query",
]

# Explicit, semantically defensible mappings ONLY (never force mappings)
HWU64_TO_MANTRA: Dict[str, Dict[str, str]] = {
    "audio_volume_up": {"mantra_intent": "increase_volume", "rationale": "Exact semantic match: increase audio volume."},
    "audio_volume_down": {"mantra_intent": "decrease_volume", "rationale": "Exact semantic match: decrease audio volume."},
    "audio_volume_mute": {"mantra_intent": "mute_volume", "rationale": "Exact semantic match: mute audio."},
    "general_commandstop": {"mantra_intent": "oos", "rationale": "Conversational stop/cancel without specific desktop handler; treat as OOS/control."},
}

CLINC150_TO_MANTRA: Dict[str, Dict[str, str]] = {
    "oos": {"mantra_intent": "oos", "rationale": "Official CLINC150 out-of-scope class maps directly to oos."},
}


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ManTra-Research-Prep/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def prepare_hwu64() -> Dict[str, Any]:
    hwu_dir = PUB / "hwu64"
    hwu_dir.mkdir(parents=True, exist_ok=True)
    lic_p = hwu_dir / "NLU_EVAL_LICENSE"
    if not lic_p.exists():
        try:
            lic_p.write_bytes(_fetch("https://raw.githubusercontent.com/xliuhw/NLU-Evaluation-Data/master/LICENSE"))
        except Exception:
            pass

    all_rows: List[Dict[str, Any]] = []
    for split, pat in [
        ("train", "https://raw.githubusercontent.com/xliuhw/NLU-Evaluation-Data/master/CrossValidation/autoGeneFromRealAnno/autoGene_2018_03_22-13_01_25_169/CrossValidation/KFold_1/trainset/{f}.csv"),
        ("test", "https://raw.githubusercontent.com/xliuhw/NLU-Evaluation-Data/master/CrossValidation/autoGeneFromRealAnno/autoGene_2018_03_22-13_01_25_169/CrossValidation/KFold_1/testset/csv/{f}.csv"),
    ]:
        split_cache = hwu_dir / f"hwu64_{split}_raw.jsonl"
        if not split_cache.exists():
            raw_split = []
            for intent in HWU64_INTENTS:
                content = _fetch(pat.format(f=intent)).decode("utf-8")
                reader = csv.DictReader(io.StringIO(content), delimiter=";")
                for row in reader:
                    txt = (row.get("answer_from_anno") or row.get("answer_from_user") or row.get("answer_normal") or row.get("answer") or row.get("text") or "").strip()
                    if not txt:
                        continue
                    raw_split.append({"utterance": txt, "original_label": intent, "split": split})
            with split_cache.open("w", encoding="utf-8", newline="\n") as f:
                for r in raw_split:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        for idx, r in enumerate(load_jsonl(split_cache)):
            mapped = HWU64_TO_MANTRA.get(r["original_label"], {}).get("mantra_intent", "oos")
            all_rows.append({
                "dataset": "hwu64",
                "sample_id": f"hwu64_{split}_{idx:05d}",
                "utterance": r["utterance"],
                "original_label": r["original_label"],
                "mapped_mantra_intent": mapped,
                "split": split,
                "is_oos_external": mapped == "oos",
            })

    out_p = hwu_dir / "normalized_hwu64.jsonl"
    with out_p.open("w", encoding="utf-8", newline="\n") as f:
        for r in all_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    return {
        "total": len(all_rows),
        "splits": dict(Counter(r["split"] for r in all_rows)),
        "unique_original_labels": len({r["original_label"] for r in all_rows}),
        "sha256_normalized": hashlib.sha256(out_p.read_bytes()).hexdigest(),
    }


def prepare_clinc150() -> Dict[str, Any]:
    c_dir = PUB / "clinc150"
    raw = json.loads((c_dir / "data_full.json").read_text(encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for raw_sp, norm_sp, is_oos_flag in [
        ("train", "train", False),
        ("val", "dev", False),
        ("test", "test", False),
        ("oos_train", "train", True),
        ("oos_val", "dev", True),
        ("oos_test", "test", True),
    ]:
        for idx, (txt, lbl) in enumerate(raw[raw_sp]):
            mapped = CLINC150_TO_MANTRA.get(lbl, {}).get("mantra_intent", "unmappable")
            rows.append({
                "dataset": "clinc150",
                "sample_id": f"clinc150_{raw_sp}_{idx:05d}",
                "utterance": txt,
                "original_label": lbl,
                "mapped_mantra_intent": mapped,
                "split": norm_sp,
                "is_oos_official": is_oos_flag or lbl == "oos",
            })
    out_p = c_dir / "normalized_clinc150.jsonl"
    with out_p.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return {
        "total": len(rows),
        "splits": dict(Counter(r["split"] for r in rows)),
        "unique_original_labels": len({r["original_label"] for r in rows}),
        "sha256_data_full": hashlib.sha256((c_dir / "data_full.json").read_bytes()).hexdigest(),
        "sha256_normalized": hashlib.sha256(out_p.read_bytes()).hexdigest(),
    }


def prepare_banking77() -> Dict[str, Any]:
    b_dir = PUB / "banking77"
    rows: List[Dict[str, Any]] = []
    for sp in ("train", "test"):
        with (b_dir / f"{sp}.csv").open("r", encoding="utf-8", newline="") as f:
            for idx, r in enumerate(csv.DictReader(f)):
                rows.append({
                    "dataset": "banking77",
                    "sample_id": f"banking77_{sp}_{idx:05d}",
                    "utterance": r["text"].strip(),
                    "original_label": r["category"].strip(),
                    "mapped_mantra_intent": "oos",
                    "split": sp,
                    "is_oos_domain": True,
                })
    out_p = b_dir / "normalized_banking77.jsonl"
    with out_p.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return {
        "total": len(rows),
        "splits": dict(Counter(r["split"] for r in rows)),
        "unique_original_labels": len({r["original_label"] for r in rows}),
        "sha256_train_csv": hashlib.sha256((b_dir / "train.csv").read_bytes()).hexdigest(),
        "sha256_test_csv": hashlib.sha256((b_dir / "test.csv").read_bytes()).hexdigest(),
        "sha256_normalized": hashlib.sha256(out_p.read_bytes()).hexdigest(),
    }


def check_overlap_with_mantra() -> Dict[str, Any]:
    v2 = load_jsonl(Path("research/datasets/native_mantra_v2/raw_candidates.jsonl"))
    p5c = load_jsonl(Path("research/experiments/phase_5c/dataset/robustness_challenge_v1.jsonl"))
    mantra_utts = {" ".join(r["utterance"].strip().lower().split()) for r in (v2 + p5c)}
    overlap = {}
    for ds in ("hwu64", "clinc150", "banking77"):
        rows = load_jsonl(PUB / ds / f"normalized_{ds}.jsonl")
        hits = [r["sample_id"] for r in rows if " ".join(r["utterance"].strip().lower().split()) in mantra_utts]
        overlap[ds] = {"total_checked": len(rows), "exact_overlap_with_mantra": len(hits), "sample_ids": hits[:10]}
    return overlap


def main() -> None:
    hwu_info = prepare_hwu64()
    clinc_info = prepare_clinc150()
    bank_info = prepare_banking77()
    overlap = check_overlap_with_mantra()

    manifest = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "datasets": {
            "hwu64": {
                "source_url": "https://github.com/alexa/dialoglue (upstream: https://github.com/xliuhw/NLU-Evaluation-Data)",
                "citation": "Liu et al., Benchmarking Natural Language Understanding Services for Building Conversational Agents (IWSDS 2019)",
                "license": "CC BY 4.0 (NLU-Evaluation-Data) / Apache-2.0 (dialoglue scripts)",
                "redistribution": "Not redistributed; downloaded locally via prepare_public_datasets.py",
                **hwu_info,
            },
            "clinc150": {
                "source_url": "https://github.com/clinc/oos-eval",
                "uci_url": "https://archive.ics.uci.edu/dataset/570/clinc150",
                "citation": "Larson et al., An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction (EMNLP 2019)",
                "license": "CC BY 3.0",
                "redistribution": "Not redistributed; downloaded locally via prepare_public_datasets.py",
                **clinc_info,
            },
            "banking77": {
                "source_url": "https://github.com/PolyAI-LDN/task-specific-datasets (HF: https://huggingface.co/datasets/PolyAI/banking77)",
                "citation": "Casanueva et al., Efficient Intent Detection with Dual Sentence Encoders (NLP4ConvAI 2020)",
                "license": "CC BY 4.0",
                "redistribution": "Not redistributed; downloaded locally via prepare_public_datasets.py",
                **bank_info,
            },
        },
        "overlap_with_mantra": overlap,
    }
    (P5C4 / "public_dataset_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Explicit label mapping manifests
    (P5C4 / "label_mapping_hwu64.json").write_text(json.dumps({
        "dataset": "hwu64",
        "total_external_labels": len(HWU64_INTENTS),
        "mapped_to_mantra_canonical": 3,
        "mapped_to_oos_or_unmappable": len(HWU64_INTENTS) - 3,
        "mappings": {
            lbl: HWU64_TO_MANTRA.get(lbl, {"mantra_intent": "oos", "rationale": "Non-desktop assistant domain (IoT/weather/alarm/calendar/email/QA); treated as OOS for ManTra."})
            for lbl in HWU64_INTENTS
        },
    }, indent=2) + "\n", encoding="utf-8", newline="\n")

    clinc_labels = sorted({r["original_label"] for r in load_jsonl(PUB / "clinc150" / "normalized_clinc150.jsonl")})
    (P5C4 / "label_mapping_clinc150.json").write_text(json.dumps({
        "dataset": "clinc150",
        "total_external_labels": len(clinc_labels),
        "mapped_to_mantra_canonical": 0,
        "mapped_to_oos_or_unmappable": len(clinc_labels),
        "policy": "Preserve all 150 in-scope CLINC150 labels for independent public NLU evaluation; map only 'oos' -> 'oos' and mark remaining 150 banking/travel/utility intents 'unmappable' to ManTra desktop ontology.",
        "mappings": {
            lbl: CLINC150_TO_MANTRA.get(lbl, {"mantra_intent": "unmappable", "rationale": "Non-desktop CLINC150 intent; evaluated under native CLINC150 labels only."})
            for lbl in clinc_labels
        },
    }, indent=2) + "\n", encoding="utf-8", newline="\n")

    bank_labels = sorted({r["original_label"] for r in load_jsonl(PUB / "banking77" / "normalized_banking77.jsonl")})
    (P5C4 / "label_mapping_banking77.json").write_text(json.dumps({
        "dataset": "banking77",
        "total_external_labels": len(bank_labels),
        "mapped_to_mantra_canonical": 0,
        "mapped_to_oos_or_unmappable": len(bank_labels),
        "policy": "All 77 banking intents are strictly out-of-domain ('oos') for desktop automation; never treated as desktop automation ground truth.",
        "mappings": {
            lbl: {"mantra_intent": "oos", "rationale": "Banking domain is out-of-scope for Windows desktop automation."}
            for lbl in bank_labels
        },
    }, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
