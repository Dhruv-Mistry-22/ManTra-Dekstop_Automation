"""System B semantic intent classifier (SB-1 through SB-6)."""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Sequence

import numpy as np

from research.system_b.adaptive import ResearchCorrectionStore
from research.system_b.entities import normalize_utterance
from research.system_b.memory import ResearchMemoryBank
from research.system_b.negation import analyze_negation
from research.system_b.ontology import (
    NORMALIZED_EXAMPLES_37,
    load_canonical_ontology,
    resolve_alias,
)

_PRONOUN_PHRASES = (
    "the file", "that file", "the app", "that app",
    "the folder", "that folder", "the command", "that command",
)
_BARE_PRONOUN_COMMANDS = {
    "open it", "open that", "close it", "close that",
    "delete it", "delete that", "rename it", "move it",
}
_UNDO_LAST_PHRASES = {
    "undo last", "undo last creation", "undo create",
    "undo the last thing", "delete what you just created",
    "delete what i just created", "remove what you just made",
    "remove what i just created", "delete last",
}


class EmbedderProtocol(Protocol):
    def encode(self, texts: Sequence[str], **kwargs: Any) -> np.ndarray:
        ...


@dataclass(frozen=True)
class SystemBPrediction:
    intent: str
    entity: str
    entity_type: str
    confidence: float
    margin: float
    negated: bool
    is_ambiguous: bool
    is_oos: bool
    requires_confirmation: bool
    metadata: Dict[str, Any] = field(default_factory=dict)


def _cosine_similarities(query_vec: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    q = query_vec / (np.linalg.norm(query_vec) + 1e-12)
    m = matrix / (np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-12)
    return m @ q


class SystemBClassifier:
    """Isolated research candidate implementing SB-1..SB-7 with strict split guards."""

    def __init__(
        self,
        isolated_db_path: Path,
        embedder: Optional[EmbedderProtocol] = None,
        oos_threshold: float = 0.38,
        ambiguity_margin: float = 0.03,
        use_entity_normalization: bool = True,
        use_context_memory: bool = True,
        use_adaptive_learning: bool = True,
        use_negation_guard: bool = True,
    ) -> None:
        self.ontology = load_canonical_ontology()
        self.oos_threshold = oos_threshold
        self.ambiguity_margin = ambiguity_margin
        self.use_entity_normalization = use_entity_normalization
        self.use_context_memory = use_context_memory
        self.use_adaptive_learning = use_adaptive_learning
        self.use_negation_guard = use_negation_guard

        self.memory = ResearchMemoryBank()
        self.corrections = ResearchCorrectionStore(db_path=isolated_db_path, allow_writes=True)
        self._embedder = embedder
        self._example_labels: List[str] = []
        self._example_embeddings: Optional[np.ndarray] = None

    def _ensure_embeddings(self) -> None:
        if self._example_embeddings is not None:
            return
        if self._embedder is None:
            os.environ["HF_HUB_OFFLINE"] = "1"
            from sentence_transformers import SentenceTransformer

            self._embedder = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)

        phrases: List[str] = []
        labels: List[str] = []
        for intent, ex_list in NORMALIZED_EXAMPLES_37.items():
            canonical = resolve_alias(intent)
            if canonical not in self.ontology:
                raise ValueError(f"Unmapped intent '{intent}' in NORMALIZED_EXAMPLES_37")
            for p in ex_list:
                phrases.append(p)
                labels.append(canonical)
        embs = np.asarray(self._embedder.encode(phrases, show_progress_bar=False), dtype=np.float32)
        self._example_labels = labels
        self._example_embeddings = embs

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        """Fit adaptive corrections strictly from dataset_split == 'train'."""
        for rec in train_samples:
            if rec.get("dataset_split") != "train":
                raise ValueError(
                    f"Refusing to fit on non-train sample '{rec.get('sample_id')}' "
                    f"(split={rec.get('dataset_split')})."
                )
            if self.use_adaptive_learning and rec.get("correction_target"):
                self.corrections.store_correction(
                    rec["utterance"],
                    rec.get("wrong_intent", "unknown"),
                    resolve_alias(rec["true_intent"]),
                )
        self._ensure_embeddings()

    def calibrate_oos_threshold(
        self, dev_samples: Sequence[Dict[str, Any]], candidate_thresholds: Sequence[float]
    ) -> float:
        """Select OOS threshold strictly on dataset_split == 'dev'."""
        for rec in dev_samples:
            if rec.get("dataset_split") != "dev":
                raise ValueError("Threshold calibration is restricted to dev split only.")
        if not dev_samples or not candidate_thresholds:
            return self.oos_threshold
        best_t = self.oos_threshold
        best_acc = -1.0
        for t in candidate_thresholds:
            self.oos_threshold = float(t)
            correct = 0
            for rec in dev_samples:
                pred = self.predict_one(rec["utterance"], split="dev")
                if pred.intent == rec["true_intent"]:
                    correct += 1
            acc = correct / len(dev_samples)
            if acc > best_acc:
                best_acc = acc
                best_t = float(t)
        self.oos_threshold = best_t
        return best_t

    def _resolve_context(self, text: str) -> tuple[str, bool]:
        norm_cmd = " ".join(text.lower().split())
        has_pronoun = any(p in norm_cmd for p in _PRONOUN_PHRASES) or bool(
            re.search(r"\b(it|that)\b", norm_cmd)
        )
        if not has_pronoun:
            return text, False
        if not self.use_context_memory:
            return text, norm_cmd in _BARE_PRONOUN_COMMANDS

        resolved_val = None
        for p in _PRONOUN_PHRASES:
            if p in norm_cmd:
                resolved_val = self.memory.resolve_pronoun(p)
                if resolved_val:
                    return norm_cmd.replace(p, resolved_val, 1), False
                break
        m_pr = re.search(r"\b(it|that)\b", norm_cmd)
        if m_pr:
            resolved_val = self.memory.resolve_pronoun(m_pr.group(1))
            if resolved_val:
                return norm_cmd[:m_pr.start()] + resolved_val + norm_cmd[m_pr.end():], False

        if norm_cmd in _BARE_PRONOUN_COMMANDS:
            return text, True
        return text, False

    def predict_one(self, utterance: str, split: str = "test") -> SystemBPrediction:
        """Read-only inference; never mutates CorrectionStore or thresholds."""
        self._ensure_embeddings()
        assert self._embedder is not None and self._example_embeddings is not None

        # 1. Single-pass negation analysis (SB-5)
        neg_res = analyze_negation(utterance) if self.use_negation_guard else None
        is_negated = bool(neg_res and neg_res.is_negated)
        working_text = neg_res.stripped_utterance if (neg_res and is_negated) else " ".join(utterance.strip().lower().split())

        if is_negated and not working_text:
            return SystemBPrediction(
                intent="negated_unknown",
                entity="",
                entity_type="",
                confidence=1.0,
                margin=1.0,
                negated=True,
                is_ambiguous=True,
                is_oos=False,
                requires_confirmation=False,
                metadata={"stage": "standalone_negation_or_cancel", "split": split},
            )

        # 2. Contextual pronoun resolution
        resolved_text, unresolved_bare = self._resolve_context(working_text)
        if unresolved_bare:
            intent = "negated_ambiguous" if is_negated else "ambiguous"
            return SystemBPrediction(
                intent=intent,
                entity="",
                entity_type="",
                confidence=1.0,
                margin=0.0,
                negated=is_negated,
                is_ambiguous=True,
                is_oos=False,
                requires_confirmation=False,
                metadata={"stage": "unresolved_pronoun", "split": split},
            )

        # 3. Creation-undo disambiguation
        if resolved_text in _UNDO_LAST_PHRASES:
            base = "undo_last_action"
            final = f"negated_{base}" if is_negated else base
            spec = self.ontology[base]
            return SystemBPrediction(
                intent=final,
                entity="",
                entity_type="",
                confidence=1.0,
                margin=1.0,
                negated=is_negated,
                is_ambiguous=False,
                is_oos=False,
                requires_confirmation=spec.destructive_or_safety_sensitive and not is_negated,
                metadata={"stage": "undo_disambiguation", "split": split},
            )

        # 4. Adaptive learning override (read-only lookup)
        if self.use_adaptive_learning:
            corr = self.corrections.check_correction(resolved_text)
            if corr:
                base = resolve_alias(corr)
                final = f"negated_{base}" if is_negated else base
                spec = self.ontology.get(base)
                return SystemBPrediction(
                    intent=final,
                    entity="",
                    entity_type="",
                    confidence=1.0,
                    margin=1.0,
                    negated=is_negated,
                    is_ambiguous=False,
                    is_oos=False,
                    requires_confirmation=bool(spec and spec.destructive_or_safety_sensitive and not is_negated),
                    metadata={"stage": "adaptive_correction", "split": split},
                )

        # 5. Entity normalization + semantic classification (SB-1, SB-2, SB-4, SB-6)
        if self.use_entity_normalization:
            norm_text, ents = normalize_utterance(resolved_text)
        else:
            norm_text, ents = resolved_text, {"app": "", "file": "", "folder": ""}

        q_emb = np.asarray(self._embedder.encode([norm_text], show_progress_bar=False), dtype=np.float32)[0]
        sims = _cosine_similarities(q_emb, self._example_embeddings)

        # Aggregate max cosine similarity per canonical intent
        per_intent: Dict[str, float] = {}
        for lbl, score in zip(self._example_labels, sims):
            s = float(score)
            if lbl not in per_intent or s > per_intent[lbl]:
                per_intent[lbl] = s

        ranked = sorted(per_intent.items(), key=lambda x: x[1], reverse=True)
        top_intent, top_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0
        margin = top_score - second_score

        entity_val = ents["app"] or ents["file"] or ents["folder"]
        entity_type = "app" if ents["app"] else ("file" if ents["file"] else ("folder" if ents["folder"] else ""))

        if top_score < self.oos_threshold:
            final = "negated_oos" if is_negated else "oos"
            return SystemBPrediction(
                intent=final,
                entity="",
                entity_type="",
                confidence=top_score,
                margin=margin,
                negated=is_negated,
                is_ambiguous=False,
                is_oos=True,
                requires_confirmation=False,
                metadata={"stage": "oos_threshold", "top_candidate": top_intent, "split": split},
            )

        if margin < self.ambiguity_margin:
            final = "negated_ambiguous" if is_negated else "ambiguous"
            return SystemBPrediction(
                intent=final,
                entity=entity_val,
                entity_type=entity_type,
                confidence=top_score,
                margin=margin,
                negated=is_negated,
                is_ambiguous=True,
                is_oos=False,
                requires_confirmation=False,
                metadata={"stage": "low_margin_ambiguity", "top_candidate": top_intent, "split": split},
            )

        base = resolve_alias(top_intent)
        final = f"negated_{base}" if is_negated else base
        spec = self.ontology[base]
        return SystemBPrediction(
            intent=final,
            entity=entity_val,
            entity_type=entity_type,
            confidence=top_score,
            margin=margin,
            negated=is_negated,
            is_ambiguous=False,
            is_oos=False,
            requires_confirmation=spec.destructive_or_safety_sensitive and not is_negated,
            metadata={"stage": "semantic_match", "normalized_text": norm_text, "split": split},
        )

    def reset(self) -> None:
        self.memory.reset()
        self.corrections.reset()

    def close(self) -> None:
        self.corrections.close()
