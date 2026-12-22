"""Isolated SQLite adaptive learning store for System B (train-only writes)."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from rapidfuzz import fuzz

from research.metrics.validation import enforce_isolated_db_path

PROD_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "mantra_v2.db"


class ResearchCorrectionStore:
    """Isolated correction store with explicit close(), reset(), and split write-guard."""

    def __init__(self, db_path: Path, allow_writes: bool = True) -> None:
        self.db_path = enforce_isolated_db_path(Path(db_path), PROD_DB_PATH)
        self.allow_writes = allow_writes
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS corrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                utterance TEXT NOT NULL UNIQUE,
                wrong_intent TEXT NOT NULL,
                correct_intent TEXT NOT NULL,
                frequency INTEGER NOT NULL DEFAULT 1,
                last_seen TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def store_correction(self, utterance: str, wrong_intent: str, correct_intent: str) -> None:
        if not self.allow_writes:
            raise RuntimeError("CorrectionStore writes are forbidden outside training split.")
        norm = " ".join(utterance.strip().lower().split())
        now = datetime.now(timezone.utc).isoformat()
        row = self._conn.execute(
            "SELECT id, frequency FROM corrections WHERE utterance = ?", (norm,)
        ).fetchone()
        if row:
            self._conn.execute(
                "UPDATE corrections SET wrong_intent=?, correct_intent=?, frequency=?, last_seen=? WHERE id=?",
                (wrong_intent, correct_intent, int(row["frequency"]) + 1, now, row["id"]),
            )
        else:
            self._conn.execute(
                "INSERT INTO corrections (utterance, wrong_intent, correct_intent, frequency, last_seen) VALUES (?, ?, ?, 1, ?)",
                (norm, wrong_intent, correct_intent, now),
            )
        self._conn.commit()

    def check_correction(
        self, utterance: str, threshold: int = 85, min_frequency: int = 2
    ) -> Optional[str]:
        norm = " ".join(utterance.strip().lower().split())
        rows = self._conn.execute(
            "SELECT utterance, correct_intent, frequency FROM corrections WHERE frequency >= ?",
            (min_frequency,),
        ).fetchall()
        best_intent = None
        best_score = -1.0
        for r in rows:
            score = fuzz.partial_ratio(norm, r["utterance"])
            if score >= threshold and score > best_score:
                best_score = score
                best_intent = r["correct_intent"]
        return best_intent

    def reset(self) -> None:
        if not self.allow_writes:
            raise RuntimeError("Cannot reset read-only CorrectionStore.")
        self._conn.execute("DELETE FROM corrections")
        self._conn.commit()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]
