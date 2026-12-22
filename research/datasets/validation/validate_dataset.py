"""Automated Phase 3B dataset quality, schema, duplicate, and leakage validator."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set

from rapidfuzz import fuzz

from research.system_b.ontology import load_canonical_ontology

REPO_ROOT = Path(__file__).resolve().parents[3]
NATIVE_RAW_PATH = REPO_ROOT / "research" / "datasets" / "native_mantra" / "raw_candidates.jsonl"
VALIDATION_DIR = REPO_ROOT / "research" / "datasets" / "validation"

REQUIRED_FIELDS = {
    "example_id", "utterance", "canonical_intent", "original_label",
    "entity_type", "entity_value", "normalized_utterance",
    "is_negated", "is_ambiguous", "is_oos", "execution_status",
    "risk_level", "conversation_id", "turn_id", "context_required",
    "paraphrase_family_id", "generation_source", "annotation_status",
    "annotator_id", "split", "notes",
}
VALID_SPLITS = {"train", "dev", "test"}
VALID_EXEC_STATUS = {
    "executable", "unavailable_dependency", "blocked_negation",
    "clarification_required", "out_of_scope", "unsupported_multi_step",
}
VALID_RISK = {"none", "low", "medium", "high", "critical"}


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def validate_records(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    ontology = load_canonical_ontology()
    valid_intents = set(ontology.keys()) | {f"negated_{k}" for k in ontology} | {
        "ambiguous", "oos", "multi_step", "negated_unknown"
    }

    errors: List[str] = []
    seen_ids: Set[str] = set()
    fam_splits: Dict[str, Set[str]] = defaultdict(set)
    conv_splits: Dict[str, Set[str]] = defaultdict(set)
    conv_turns: Dict[str, List[int]] = defaultdict(list)
    split_intents: Dict[str, Set[str]] = defaultdict(set)
    all_intents: Set[str] = set()

    for idx, r in enumerate(records):
        missing = REQUIRED_FIELDS - set(r.keys())
        if missing:
            errors.append(f"Row {idx}: missing fields {sorted(missing)}")
            continue
        eid = r["example_id"]
        if eid in seen_ids:
            errors.append(f"Duplicate example_id: {eid}")
        seen_ids.add(eid)

        if not isinstance(r["utterance"], str) or not r["utterance"].strip():
            errors.append(f"{eid}: empty utterance")
        if r["canonical_intent"] not in valid_intents:
            errors.append(f"{eid}: invalid canonical_intent '{r['canonical_intent']}'")
        if r["split"] not in VALID_SPLITS:
            errors.append(f"{eid}: invalid split '{r['split']}'")
        if r["execution_status"] not in VALID_EXEC_STATUS:
            errors.append(f"{eid}: invalid execution_status '{r['execution_status']}'")
        if r["risk_level"] not in VALID_RISK:
            errors.append(f"{eid}: invalid risk_level '{r['risk_level']}'")
        if not isinstance(r["turn_id"], int) or r["turn_id"] < 1:
            errors.append(f"{eid}: invalid turn_id {r['turn_id']}")

        # Label / execution_status consistency
        ci = r["canonical_intent"]
        if ci in ontology:
            expected_es = "executable" if ontology[ci].execution_available else "unavailable_dependency"
            if r["execution_status"] != expected_es:
                errors.append(f"{eid}: {ci} has execution_status={r['execution_status']}, expected {expected_es}")
        if r["is_negated"] and r["execution_status"] != "blocked_negation":
            errors.append(f"{eid}: negated example must have blocked_negation")
        if r["is_oos"] and r["execution_status"] != "out_of_scope":
            errors.append(f"{eid}: oos example must have out_of_scope")
        if bool(r["entity_type"]) != bool(r["entity_value"]):
            errors.append(f"{eid}: entity_type/entity_value mismatch")

        fam_splits[r["paraphrase_family_id"]].add(r["split"])
        conv_splits[r["conversation_id"]].add(r["split"])
        conv_turns[r["conversation_id"]].append(r["turn_id"])
        split_intents[r["split"]].add(ci)
        all_intents.add(ci)

    # Leakage checks
    fam_leaks = [f for f, s in fam_splits.items() if len(s) > 1]
    conv_leaks = [c for c, s in conv_splits.items() if len(s) > 1]
    for f in fam_leaks:
        errors.append(f"Paraphrase-family leakage: {f} -> {sorted(fam_splits[f])}")
    for c in conv_leaks:
        errors.append(f"Conversation leakage: {c} -> {sorted(conv_splits[c])}")
    for c, turns in conv_turns.items():
        if turns != list(range(1, len(turns) + 1)):
            errors.append(f"Conversation {c} non-sequential turns: {turns}")

    # Duplicate & near-duplicate checks
    exact_cross_split = []
    norm_cross_split = []
    near_cross_split = []

    seen_exact: Dict[str, Dict[str, Any]] = {}
    seen_norm: Dict[str, Dict[str, Any]] = {}
    for r in records:
        u = " ".join(r["utterance"].strip().lower().split())
        nu = " ".join(r["normalized_utterance"].strip().lower().split())
        if u in seen_exact and seen_exact[u]["split"] != r["split"]:
            exact_cross_split.append((seen_exact[u]["example_id"], r["example_id"], u))
        seen_exact.setdefault(u, r)
        if nu in seen_norm and seen_norm[nu]["split"] != r["split"]:
            norm_cross_split.append((seen_norm[nu]["example_id"], r["example_id"], nu))
        seen_norm.setdefault(nu, r)

    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            a, b = records[i], records[j]
            if a["split"] == b["split"]:
                continue
            score = fuzz.ratio(a["utterance"].lower(), b["utterance"].lower())
            if score >= 95:
                near_cross_split.append((a["example_id"], b["example_id"], round(score, 1), a["utterance"], b["utterance"]))

    # Class coverage check for the 37 canonical intents
    missing_37 = {}
    canonical_37 = set(ontology.keys())
    for sp in VALID_SPLITS:
        miss = sorted(canonical_37 - split_intents[sp])
        if miss:
            missing_37[sp] = miss
            errors.append(f"Split '{sp}' missing canonical intents: {miss}")

    # Entity overlap across splits (informational, expected when testing shared apps/files)
    split_entities: Dict[str, Set[str]] = defaultdict(set)
    for r in records:
        if r["entity_value"]:
            split_entities[r["split"]].add(r["entity_value"])

    return {
        "total_records": len(records),
        "split_counts": dict(Counter(r["split"] for r in records)),
        "execution_status_counts": dict(Counter(r["execution_status"] for r in records)),
        "intent_counts": dict(Counter(r["canonical_intent"] for r in records)),
        "paraphrase_family_leaks": len(fam_leaks),
        "conversation_leaks": len(conv_leaks),
        "exact_cross_split_duplicates": exact_cross_split,
        "normalized_cross_split_templates": len(norm_cross_split),
        "near_cross_split_duplicates": near_cross_split,
        "missing_37_intents_by_split": missing_37,
        "entity_overlap_train_test": sorted(split_entities["train"] & split_entities["test"]),
        "errors": errors,
    }


def write_validation_reports(summary: Dict[str, Any]) -> None:
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    dup_md = [
        "# Duplicate & Leakage Report (Phase 3B)",
        "",
        f"- **Total Records Checked:** {summary['total_records']}",
        f"- **Paraphrase-Family Cross-Split Leaks:** {summary['paraphrase_family_leaks']}",
        f"- **Conversation Cross-Split Leaks:** {summary['conversation_leaks']}",
        f"- **Exact Cross-Split Duplicate Utterances:** {len(summary['exact_cross_split_duplicates'])}",
        f"- **Near-Duplicate Cross-Split Utterances (RapidFuzz >= 95):** {len(summary['near_cross_split_duplicates'])}",
        f"- **Shared Normalized Templates Across Splits (`normalized_utterance`):** {summary['normalized_cross_split_templates']} *(expected when distinct entities like `chrome` vs `vlc` share `open [APP]`)*",
        f"- **Shared Entity Values (`train` ∩ `test`):** {len(summary['entity_overlap_train_test'])} entities ({', '.join(summary['entity_overlap_train_test'][:10])}...)",
    ]
    if summary["exact_cross_split_duplicates"]:
        dup_md.append("\n## Exact Cross-Split Duplicates\n")
        for a, b, u in summary["exact_cross_split_duplicates"]:
            dup_md.append(f"- `{a}` vs `{b}`: `{u}`")
    if summary["near_cross_split_duplicates"]:
        dup_md.append("\n## Near-Duplicate Cross-Split Pairs (>=95)\n")
        for a, b, sc, ua, ub in summary["near_cross_split_duplicates"]:
            dup_md.append(f"- `{a}` vs `{b}` (score={sc}): `{ua}` / `{ub}`")
    (VALIDATION_DIR / "duplicate_and_leakage_report.md").write_text("\n".join(dup_md) + "\n", encoding="utf-8")

    val_md = [
        "# Dataset Validation Report (Phase 3B)",
        "",
        f"- **Total Records:** {summary['total_records']}",
        f"- **Split Counts:** `{summary['split_counts']}`",
        f"- **Execution Status Counts:** `{summary['execution_status_counts']}`",
        f"- **Missing Canonical 37 Intents by Split:** `{summary['missing_37_intents_by_split']}`",
        f"- **Validation Errors Count:** {len(summary['errors'])}",
    ]
    if summary["errors"]:
        val_md.append("\n## Detected Errors\n")
        for e in summary["errors"]:
            val_md.append(f"- {e}")
    else:
        val_md.append("\nAll automated schema, label-consistency, split-coverage, and leakage checks passed with 0 errors.")
    (VALIDATION_DIR / "dataset_validation_report.md").write_text("\n".join(val_md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    recs = load_jsonl(NATIVE_RAW_PATH)
    res = validate_records(recs)
    write_validation_reports(res)
    print(f"Validated {res['total_records']} records | errors={len(res['errors'])} | exact_dups={len(res['exact_cross_split_duplicates'])} | near_dups={len(res['near_cross_split_duplicates'])}")
    if res["errors"] or res["exact_cross_split_duplicates"] or res["near_cross_split_duplicates"]:
        raise SystemExit(1)
