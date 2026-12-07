"""Tests for CSV exhibitor ingestion, subsidiary deduplication, and SQL CPQM report."""
from pathlib import Path

from signal_holdout_lab.cli import run_csv_experiment


def test_sample_exhibitors_csv_merges_subsidiaries_and_computes_cpqm() -> None:
    csv_path = Path(__file__).resolve().parents[1] / "datasets" / "sample_exhibitors.csv"
    md, unique_accounts, treated_meetings = run_csv_experiment(
        csv_path,
        experiment_id="whx-2027",
        holdout_ratio=0.25,
        campaign_spend_eur=1200.0,
    )
    # 16 raw rows with AlpenSpine GmbH + AlpenSpine MedTech EMEA AG merged into 15 canonical accounts
    assert unique_accounts == 15
    assert "merged duplicates: `1`" in md
    assert treated_meetings > 0
    assert "Cost per Qualified Meeting (CPQM)" in md
    assert "€" in md
