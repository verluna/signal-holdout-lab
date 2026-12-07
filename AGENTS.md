# signal-holdout-lab — Agent Operating Guide

B2B event/intent signal entity resolution and deterministic SHA-256 holdout attribution sandbox with pure SQL lift and bounce-distribution analytics.

## Stack & Environment
- **Language:** Python >= 3.11 (stdlib-only runtime; `dependencies = []`)
- **Test Runner:** `pytest>=8.0` (`pythonpath = ["src"]`, `testpaths = ["tests"]`)

## Executable Commands
- **Install Dev Deps:** `pip install -e ".[dev]"` (or `pip install pytest`)
- **Run Tests:** `pytest -v`
- **Single Test:** `pytest -v -k "<test_name>"`

## Repository Map
- `src/signal_holdout_lab/lab.py` — Canonical account entity resolution, SHA-256 holdout bucketing, and pure-SQL cohort lift / bounce outlier analytics.
- `tests/test_lab.py` — Entity resolution, zero-leak cohort assignment, and SQL lift verification tests.
- `specs/CONSTITUTION.md` — Non-negotiable engineering & domain invariants.
- `specs/TEMPLATE.md` — Spec-Driven Development template for non-trivial changes.
- `.beads/tasks.jsonl` — Git-backed task & dependency ledger for multi-session continuity.

## Working Agreements & Boundaries
### Always Do
- Keep runtime `dependencies = []` (Python >=3.11 stdlib + SQLite only) unless explicitly approved.
- Cohort assignment must remain 100% deterministic via `SHA-256(experiment_salt + canonical_account_id)` with zero cross-subsidiary leakage.
- Keep cohort lift and per-mailbox bounce outlier calculations in auditable pure SQL CTEs.
- Write or update unit tests in `tests/` for every behavioral change or bug fix.
- Log out-of-scope bugs or follow-up work in `.beads/tasks.jsonl` rather than expanding PR scope.

### Ask First
- Adding any new third-party dependency to `pyproject.toml`.
- Changing public module APIs, CLI flags, or SQL/ledger schemas.
- Modifying `.github/workflows/*.md` or `.lock.yml` permissions/safe-outputs.

### Never Do
- Never introduce non-deterministic randomness (`random.random`) into holdout assignment.
- Never commit real customer/account exports or PII.
- Never add third-party runtime dependencies without approval.

## Definition of Done
Before opening or updating a PR, run and verify all checks pass:
1. `pytest -v`
