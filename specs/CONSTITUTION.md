# signal-holdout-lab — Constitution

Non-negotiable engineering and domain invariants. All specs, PRs, and agent sessions must uphold these rules.

## Core Invariants
- Keep runtime `dependencies = []` (Python >=3.11 stdlib + SQLite only) unless explicitly approved.
- Cohort assignment must remain 100% deterministic via `SHA-256(experiment_salt + canonical_account_id)` with zero cross-subsidiary leakage.
- Keep cohort lift and per-mailbox bounce outlier calculations in auditable pure SQL CTEs.

## Workflow Discipline
1. **Spec before code** for any multi-file feature or schema change (use `specs/TEMPLATE.md`).
2. **Deterministic verification** — every PR must pass CI (Pytest).
3. **Minimal diff & isolated scope** — keep PRs focused; log discovered side-issues in `.beads/tasks.jsonl`.
4. **Zero secret leakage** — never commit credentials, tokens, or real customer PII.
