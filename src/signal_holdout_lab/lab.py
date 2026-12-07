"""Entity resolution, deterministic SHA-256 holdout splits, and pure-SQL cohort analytics."""
from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass

LEGAL_SUFFIXES: tuple[str, ...] = (
    "gmbh",
    "ag",
    "inc",
    "llc",
    "ltd",
    "corp",
    "fze",
    "emea",
    "dach",
    "medtech",
    "medical",
    "group",
)


@dataclass(frozen=True)
class CohortLiftReport:
    treatment_accounts: int
    holdout_accounts: int
    treatment_rate: float
    holdout_rate: float
    absolute_lift: float


def canonicalize_company_name(raw_name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (raw_name or "").lower())
    tokens = [t for t in cleaned.split() if t and t not in LEGAL_SUFFIXES]
    return "-".join(tokens) if tokens else "unknown"


def assign_holdout_cohort(canonical_account_id: str, *, experiment_id: str, holdout_ratio: float = 0.20) -> str:
    if not 0.0 < holdout_ratio < 1.0:
        raise ValueError("holdout_ratio must be between 0 and 1")
    digest = hashlib.sha256(f"{experiment_id}::{canonical_account_id}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) / 0xFFFFFFFF
    return "HOLDOUT" if bucket < holdout_ratio else "TREATMENT"


class HoldoutAttributionLab:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._conn.executescript(
            """
            CREATE TABLE accounts (
                canonical_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                cohort TEXT NOT NULL CHECK (cohort IN ('TREATMENT', 'HOLDOUT'))
            );
            CREATE TABLE outcomes (
                canonical_id TEXT NOT NULL,
                meeting_booked INTEGER NOT NULL CHECK (meeting_booked IN (0, 1)),
                FOREIGN KEY (canonical_id) REFERENCES accounts(canonical_id)
            );
            CREATE TABLE mailbox_sends (
                mailbox_id TEXT NOT NULL,
                sent_count INTEGER NOT NULL,
                bounced_count INTEGER NOT NULL
            );
            """
        )

    def ingest_signal(self, raw_company_name: str, *, experiment_id: str, holdout_ratio: float = 0.20) -> tuple[str, str]:
        cid = canonicalize_company_name(raw_company_name)
        cohort = assign_holdout_cohort(cid, experiment_id=experiment_id, holdout_ratio=holdout_ratio)
        self._conn.execute(
            "INSERT OR IGNORE INTO accounts (canonical_id, display_name, cohort) VALUES (?, ?, ?)",
            (cid, raw_company_name.strip(), cohort),
        )
        self._conn.commit()
        return cid, cohort

    def record_outcome(self, canonical_id: str, *, meeting_booked: bool) -> None:
        self._conn.execute(
            "INSERT INTO outcomes (canonical_id, meeting_booked) VALUES (?, ?)",
            (canonical_id, 1 if meeting_booked else 0),
        )
        self._conn.commit()

    def compute_cohort_lift(self) -> CohortLiftReport:
        sql = """
        WITH account_outcomes AS (
            SELECT
                a.canonical_id,
                a.cohort,
                COALESCE(MAX(o.meeting_booked), 0) AS converted
            FROM accounts a
            LEFT JOIN outcomes o ON o.canonical_id = a.canonical_id
            GROUP BY a.canonical_id, a.cohort
        )
        SELECT
            cohort,
            COUNT(*) AS n_accounts,
            AVG(CAST(converted AS REAL)) AS conv_rate
        FROM account_outcomes
        GROUP BY cohort
        """
        stats: dict[str, tuple[int, float]] = {}
        for cohort, n_acc, rate in self._conn.execute(sql).fetchall():
            stats[cohort] = (int(n_acc), float(rate))

        t_n, t_rate = stats.get("TREATMENT", (0, 0.0))
        h_n, h_rate = stats.get("HOLDOUT", (0, 0.0))
        return CohortLiftReport(
            treatment_accounts=t_n,
            holdout_accounts=h_n,
            treatment_rate=round(t_rate, 4),
            holdout_rate=round(h_rate, 4),
            absolute_lift=round(t_rate - h_rate, 4),
        )

    def record_mailbox_batch(self, mailbox_id: str, *, sent: int, bounced: int) -> None:
        self._conn.execute(
            "INSERT INTO mailbox_sends (mailbox_id, sent_count, bounced_count) VALUES (?, ?, ?)",
            (mailbox_id, sent, bounced),
        )
        self._conn.commit()

    def flag_unhealthy_mailboxes(self, *, max_bounce_rate: float = 0.02) -> list[tuple[str, float]]:
        sql = """
        SELECT
            mailbox_id,
            CAST(SUM(bounced_count) AS REAL) / NULLIF(SUM(sent_count), 0) AS bounce_rate
        FROM mailbox_sends
        GROUP BY mailbox_id
        HAVING bounce_rate > ?
        ORDER BY bounce_rate DESC
        """
        return [(r[0], round(float(r[1]), 4)) for r in self._conn.execute(sql, (max_bounce_rate,)).fetchall()]
