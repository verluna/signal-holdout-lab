# Spec: Trade-Show Exhibitor CSV Ingestion & Pure-SQL Holdout/CPQM CLI

- **Status:** Implemented
- **Owner:** Tolga Oral (@MonetixPayne)
- **Bead ID:** `bd-002`

## 1. Intent (What & Why)
Enable running deterministic trade-show/intent signal holdout experiments directly from CSV exports (`company,meeting_booked,spend_eur`) with zero third-party dependencies (`dependencies = []`), outputting an auditable Markdown report of entity deduplication, `SHA-256` cohort lift, and Cost per Qualified Meeting (CPQM).

## 2. Non-Goals (Out of Scope)
- No pandas/DuckDB/numpy runtime dependencies (Python stdlib `csv` + `sqlite3` only).
- No real customer/prospect PII committed to the repository (synthetic fixture only).

## 3. Technical Plan
- **Affected modules:**
  - New: `datasets/sample_exhibitors.csv` (synthetic MedTech/SaaS exhibitor fixture with regional legal variants)
  - New: `src/signal_holdout_lab/cli.py` (`load_exhibitor_csv`, `compute_cpqm_sql`, `render_experiment_markdown`, CLI entrypoint)
  - New: `tests/test_cli_and_csv.py` (unit tests for cross-subsidiary deduplication, CPQM SQL query, and Markdown output)
  - Updated: `README.md`, `.beads/tasks.jsonl`
- **Security & compliance invariants checked:**
  - Zero `random.random` calls; 100% deterministic `SHA-256(experiment_id + canonical_id)` cohort assignment.
  - All lift and CPQM metrics computed via auditable SQL CTEs.

## 4. Granular Tasks
- [x] Add synthetic `datasets/sample_exhibitors.csv` fixture
- [x] Implement `src/signal_holdout_lab/cli.py` with pure-SQL CPQM computation
- [x] Add unit tests in `tests/test_cli_and_csv.py`
- [x] Update `README.md` and `.beads/tasks.jsonl`

## 5. Verification
```bash
pytest -v
PYTHONPATH=src python3 -m signal_holdout_lab.cli --csv datasets/sample_exhibitors.csv --experiment whx-2027 --spend-eur 1200
```
