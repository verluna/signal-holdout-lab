# signal-holdout-lab

B2B conference/intent signal entity resolution and pre-registered `SHA-256` holdout experimentation sandbox in Python + pure SQL.

## Why It Exists

Most B2B GTM teams claim causality from noisy correlation ("we emailed 500 trade-show exhibitors and booked 12 meetings") or hide single-mailbox deliverability failures behind team-wide average bounce rates.

This repository enforces three statistical and operational disciplines:

1. **Canonical Account Entity Resolution:** Normalizes legal suffixes (`GmbH`, `AG`, `Inc.`, `FZE`, `EMEA`) so subsidiaries and regional divisions map to one canonical account ID before assignment.
2. **Deterministic `SHA-256` Holdout Assignment (`0` Cohort Leaks):** Hash-buckets canonical account IDs (`experiment_salt + canonical_account_id`) into `TREATMENT` vs. `HOLDOUT` cohorts reproducibly across re-runs.
3. **Pure-SQL Cohort Lift & Per-Mailbox Bounce Distributions:** Computes treatment vs. holdout conversion lift via SQL CTEs and flags outlier mailboxes exceeding bounce guardrails even when the global average looks healthy.

## Quickstart

```bash
pip install pytest
pytest -v

# Run deterministic SHA-256 holdout & CPQM report on a trade-show exhibitor CSV
PYTHONPATH=src python3 -m signal_holdout_lab.cli \
  --csv datasets/sample_exhibitors.csv \
  --experiment whx-2027 \
  --spend-eur 1200
```
