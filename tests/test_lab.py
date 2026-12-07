"""Tests for entity resolution, zero-leak holdout splits, and SQL attribution queries."""
from signal_holdout_lab.lab import HoldoutAttributionLab, assign_holdout_cohort, canonicalize_company_name


def test_entity_resolution_merges_regional_legal_variants() -> None:
    assert canonicalize_company_name("Silony Medical GmbH") == "silony"
    assert canonicalize_company_name("Silony MedTech EMEA AG") == "silony"


def test_deterministic_holdout_has_zero_leakage_on_reruns() -> None:
    first = assign_holdout_cohort("ulrich-spine", experiment_id="whx-2027", holdout_ratio=0.2)
    second = assign_holdout_cohort("ulrich-spine", experiment_id="whx-2027", holdout_ratio=0.2)
    assert first == second


def test_sql_cohort_lift_and_per_mailbox_outlier_detection() -> None:
    lab = HoldoutAttributionLab()
    for idx in range(50):
        cid, cohort = lab.ingest_signal(f"OrthoDevice-{idx} GmbH", experiment_id="q1-exp", holdout_ratio=0.25)
        if cohort == "TREATMENT" and idx % 5 == 0:
            lab.record_outcome(cid, meeting_booked=True)

    report = lab.compute_cohort_lift()
    assert report.treatment_accounts + report.holdout_accounts == 50
    assert report.holdout_rate == 0.0
    assert report.absolute_lift > 0.0

    # Global bounce rate is (1 + 1 + 14) / 1000 = 1.6% (<2%), hiding a broken 7% mailbox!
    lab.record_mailbox_batch("mbx-1@tryacme.de", sent=400, bounced=1)
    lab.record_mailbox_batch("mbx-2@tryacme.de", sent=400, bounced=1)
    lab.record_mailbox_batch("mbx-3@tryacme.de", sent=200, bounced=14)

    flagged = lab.flag_unhealthy_mailboxes(max_bounce_rate=0.02)
    assert flagged == [("mbx-3@tryacme.de", 0.07)]
