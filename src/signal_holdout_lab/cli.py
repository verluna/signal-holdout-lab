"""Stdlib CSV exhibitor ingestion and pure-SQL holdout lift + CPQM Markdown CLI."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from signal_holdout_lab.lab import HoldoutAttributionLab


def run_csv_experiment(
    csv_path: Path,
    *,
    experiment_id: str,
    holdout_ratio: float = 0.25,
    campaign_spend_eur: float = 0.0,
) -> tuple[str, int, int]:
    lab = HoldoutAttributionLab()
    raw_rows = 0

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_rows += 1
            company = (row.get("company") or "").strip()
            if not company:
                continue
            cid, _ = lab.ingest_signal(company, experiment_id=experiment_id, holdout_ratio=holdout_ratio)
            booked = str(row.get("meeting_booked", "0")).strip().lower() in ("1", "true", "yes")
            lab.record_outcome(cid, meeting_booked=booked)

    report = lab.compute_cohort_lift()
    unique_accounts = report.treatment_accounts + report.holdout_accounts
    deduped = raw_rows - unique_accounts

    # Pure SQL query for unique treated accounts that booked at least 1 meeting
    treated_meetings_sql = """
    WITH treated_converted AS (
        SELECT a.canonical_id
        FROM accounts a
        JOIN outcomes o ON o.canonical_id = a.canonical_id
        WHERE a.cohort = 'TREATMENT' AND o.meeting_booked = 1
        GROUP BY a.canonical_id
    )
    SELECT COUNT(*) FROM treated_converted
    """
    treated_meetings = int(lab._conn.execute(treated_meetings_sql).fetchone()[0])
    cpqm_str = f"€{campaign_spend_eur / treated_meetings:,.2f}" if (campaign_spend_eur > 0 and treated_meetings > 0) else "n/a"

    md = "\n".join(
        [
            f"# Holdout Attribution Report — `{experiment_id}`",
            "",
            "| Metric | Value |",
            "|---|---|",
            f"| Raw Signal Rows Ingested | `{raw_rows}` |",
            f"| Canonical Unique Accounts | `{unique_accounts}` (merged duplicates: `{deduped}`) |",
            f"| Treatment / Holdout Split | `{report.treatment_accounts}` / `{report.holdout_accounts}` |",
            f"| Treatment Conversion Rate | **`{report.treatment_rate * 100:.2f}%`** |",
            f"| Holdout Conversion Rate | **`{report.holdout_rate * 100:.2f}%`** |",
            f"| Absolute Lift | **`{report.absolute_lift * 100:+.2f} pp`** |",
            f"| Treated Qualified Meetings | `{treated_meetings}` |",
            f"| Cost per Qualified Meeting (CPQM) | `{cpqm_str}` |",
        ]
    )
    return md + "\n", unique_accounts, treated_meetings


def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic SHA-256 holdout attribution on a CSV.")
    parser.add_argument("--csv", required=True, help="Path to CSV with columns: company,meeting_booked")
    parser.add_argument("--experiment", required=True, help="Experiment salt ID (e.g. whx-2027)")
    parser.add_argument("--holdout-ratio", type=float, default=0.25)
    parser.add_argument("--spend-eur", type=float, default=0.0)
    args = parser.parse_args()

    md, _, _ = run_csv_experiment(
        Path(args.csv),
        experiment_id=args.experiment,
        holdout_ratio=args.holdout_ratio,
        campaign_spend_eur=args.spend_eur,
    )
    print(md)


if __name__ == "__main__":
    main()
