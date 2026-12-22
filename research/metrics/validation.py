"""Research infrastructure validation, leakage checks, DB isolation, and serialization."""

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Set

import yaml

VALID_SPLITS = {"train", "dev", "test"}
VALID_ENTITY_TYPES = {"app", "file", "folder", "command", "text"}
VALID_PHRASING_STYLES = {
    "direct",
    "paraphrase",
    "informal",
    "negated",
    "pronoun_context",
    "noisy_typo",
    "compound",
}
VALID_RISK_LEVELS = {"none", "low", "medium", "high", "critical"}
VALID_ANNOTATION_STATUS = {"draft", "verified", "adjudicated"}
SPECIAL_EVAL_LABELS = {"ambiguous", "oos", "multi_step"}

NATIVE_REQUIRED_FIELDS = {
    "sample_id",
    "utterance",
    "conversation_id",
    "turn_id",
    "true_intent",
    "true_entities",
    "entity_types",
    "category",
    "phrasing_style",
    "negation",
    "ambiguity",
    "context_dependency",
    "destructive_risk",
    "paraphrase_family_id",
    "annotation_status",
    "annotator_id",
    "dataset_split",
}


def load_valid_ontology_intents(ontology_path: Path) -> Set[str]:
    """Load the verified 37 production intents plus allowed special evaluation labels."""
    data = json.loads(ontology_path.read_text(encoding="utf-8"))
    base_intents = {item["intent"] for item in data["intents"]}
    negated_intents = {f"negated_{intent}" for intent in base_intents}
    return base_intents | negated_intents | SPECIAL_EVAL_LABELS


def validate_native_dataset(
    records: Iterable[Dict[str, Any]],
    valid_intents: Set[str],
) -> List[str]:
    """Validate schema fields, label validity, duplicate IDs, and split leakage."""
    errors: List[str] = []
    seen_ids: Set[str] = set()
    family_splits: Dict[str, Set[str]] = {}
    conv_splits: Dict[str, Set[str]] = {}

    for idx, rec in enumerate(records):
        missing = NATIVE_REQUIRED_FIELDS - set(rec.keys())
        if missing:
            errors.append(f"Row {idx}: missing fields {sorted(missing)}")
            continue

        sid = rec["sample_id"]
        if not isinstance(sid, str) or not sid.strip():
            errors.append(f"Row {idx}: invalid sample_id")
        elif sid in seen_ids:
            errors.append(f"Row {idx}: duplicate sample_id '{sid}'")
        seen_ids.add(sid)

        if not isinstance(rec["utterance"], str) or not rec["utterance"].strip():
            errors.append(f"Row {idx} ({sid}): empty utterance")

        if rec["true_intent"] not in valid_intents:
            errors.append(f"Row {idx} ({sid}): invalid true_intent '{rec['true_intent']}'")

        split = rec["dataset_split"]
        if split not in VALID_SPLITS:
            errors.append(f"Row {idx} ({sid}): invalid dataset_split '{split}'")

        if not isinstance(rec["turn_id"], int) or rec["turn_id"] < 1:
            errors.append(f"Row {idx} ({sid}): turn_id must be integer >= 1")

        if not set(rec["entity_types"]).issubset(VALID_ENTITY_TYPES):
            errors.append(f"Row {idx} ({sid}): invalid entity_types {rec['entity_types']}")

        if rec["phrasing_style"] not in VALID_PHRASING_STYLES:
            errors.append(f"Row {idx} ({sid}): invalid phrasing_style '{rec['phrasing_style']}'")

        if rec["destructive_risk"] not in VALID_RISK_LEVELS:
            errors.append(f"Row {idx} ({sid}): invalid destructive_risk '{rec['destructive_risk']}'")

        if rec["annotation_status"] not in VALID_ANNOTATION_STATUS:
            errors.append(f"Row {idx} ({sid}): invalid annotation_status '{rec['annotation_status']}'")

        fam = rec["paraphrase_family_id"]
        family_splits.setdefault(fam, set()).add(split)

        cid = rec["conversation_id"]
        conv_splits.setdefault(cid, set()).add(split)

    for fam, splits in family_splits.items():
        if len(splits) > 1:
            errors.append(f"Paraphrase-family leakage: '{fam}' spans splits {sorted(splits)}")

    for cid, splits in conv_splits.items():
        if len(splits) > 1:
            errors.append(f"Conversation split leakage: '{cid}' spans splits {sorted(splits)}")

    return errors


def enforce_isolated_db_path(candidate_db_path: Path, forbidden_prod_db: Path) -> Path:
    """Reject any path resolving to the production SQLite database."""
    resolved_candidate = candidate_db_path.resolve()
    resolved_forbidden = forbidden_prod_db.resolve()
    if resolved_candidate == resolved_forbidden:
        raise ValueError(
            f"Refusing to use production database '{resolved_forbidden}' in research benchmark."
        )
    return resolved_candidate


def validate_experiment_config(config_path: Path) -> Dict[str, Any]:
    """Load and validate required sections of experiment_config.yaml."""
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    for key in ("offline_mode", "isolation", "thresholds", "tracks"):
        if key not in cfg:
            raise ValueError(f"Missing required config section: '{key}'")
    if cfg["isolation"].get("allow_production_db_write") is not False:
        raise ValueError("allow_production_db_write must be false.")
    if cfg["tracks"]["public_nlu"].get("combine_with_native") is not False:
        raise ValueError("public_nlu.combine_with_native must be false.")
    return cfg


def serialize_raw_results(output_path: Path, payload: Dict[str, Any]) -> Path:
    """Serialize raw benchmark outputs deterministically to JSON without touching results/ in tests."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return output_path


def check_conversation_turn_order(records: Iterable[Dict[str, Any]]) -> List[str]:
    """Verify turn_id values within each conversation_id are strictly increasing without duplicates."""
    errors: List[str] = []
    conv_turns: Dict[str, List[int]] = {}
    for rec in records:
        conv_turns.setdefault(rec["conversation_id"], []).append(rec["turn_id"])
    for cid, turns in conv_turns.items():
        if len(turns) != len(set(turns)):
            errors.append(f"Duplicate turn_id in conversation '{cid}': {turns}")
        elif turns != sorted(turns):
            errors.append(f"Out-of-order turn_id in conversation '{cid}': {turns}")
    return errors


def detect_utterance_duplicates(
    records: Iterable[Dict[str, Any]],
    near_dup_threshold: int = 95,
) -> List[str]:
    """Flag exact cross-split utterance duplicates and cross-split near-duplicates without shared family."""
    from rapidfuzz import fuzz

    errors: List[str] = []
    items = list(records)
    seen_norm: Dict[str, Dict[str, Any]] = {}
    for rec in items:
        norm = " ".join(rec["utterance"].strip().lower().split())
        if norm in seen_norm:
            prev = seen_norm[norm]
            if prev["dataset_split"] != rec["dataset_split"]:
                errors.append(
                    f"Cross-split exact duplicate utterance '{norm}' "
                    f"({prev['sample_id']}:{prev['dataset_split']} vs {rec['sample_id']}:{rec['dataset_split']})"
                )
        else:
            seen_norm[norm] = rec

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a["dataset_split"] == b["dataset_split"]:
                continue
            if a["paraphrase_family_id"] == b["paraphrase_family_id"]:
                continue
            score = fuzz.ratio(a["utterance"].lower(), b["utterance"].lower())
            if score >= near_dup_threshold:
                errors.append(
                    f"Cross-split near-duplicate (score={score:.1f}) between "
                    f"{a['sample_id']} ({a['dataset_split']}) and {b['sample_id']} ({b['dataset_split']})"
                )
    return errors


def check_split_class_coverage(
    records: Iterable[Dict[str, Any]],
    required_splits: tuple[str, ...] = ("train", "dev", "test"),
) -> List[str]:
    """Report any intent class missing from any required dataset split."""
    errors: List[str] = []
    split_intents: Dict[str, Set[str]] = {s: set() for s in required_splits}
    all_intents: Set[str] = set()
    for rec in records:
        intent = rec["true_intent"]
        split = rec["dataset_split"]
        all_intents.add(intent)
        if split in split_intents:
            split_intents[split].add(intent)
    for split in required_splits:
        missing = sorted(all_intents - split_intents[split])
        if missing:
            errors.append(f"Split '{split}' missing intent classes: {missing}")
    return errors
