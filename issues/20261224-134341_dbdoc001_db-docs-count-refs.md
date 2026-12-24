# Fix the per-store attribute count and the dangling work-item references in the DB documents

## Priority
Medium

## Summary
`deployment_01` says the store inventory has five per-store attributes while `db_08` and three other documents say six; `db_03` and `db_07` cite work-item ids that no document defines, and `db_07` carries a stray template placeholder. Fix all of them in one documentation change.

## Background
- `docs/90_deployment/deployment_01_deployment.md` line 327 says `the SQLite-store inventory and its five per-store attributes are maintained by active databases`. `docs/41_db/db_08_active_databases.md` line 23 lists six: Owner, Config source, Schema authority, Connection owner, Lifecycle, and recovery classification, and `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 24, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` line 50, and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 85 say six (Explicit in code of the docs: `rg -n "per-store attributes" docs`). The count is written in five documents; only `docs/41_db/db_08_active_databases.md` owns it.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` line 123 ends a bullet with `(Plan UNK-04)`; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 201 (the `rpo_seconds` row) and line 206 cite `UNK-01`. No document defines `UNK-01` or `UNK-04` (`rg -n "UNK-0[14]" docs --glob '!docs/10_adr/**'` finds only these three uses, and `docs/00_governance/` has no definition); they are ids of a past work-item table, not durable references.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 206 ends with the text `{defer the drill cadence until UNK-01}`, a leftover template placeholder in the published paragraph.
- Review scope: `docs/24_eventbus/`, `docs/40_shared/`, `docs/41_db/`. Mechanical checks were clean (`check_docs_structure.py`, `check_docs_consistency.py --domain eventbus|shared|db`, `check_docs_content_policy.py`); cited paths and anchors resolve; EventBus routes and table columns match code (ad hoc scripts of this review, Derived). The EventBus and shared documents were not compared with code line by line beyond names and structure.

## Problem
A numeric fact has two values in the repository, three statements cite ids that cannot be resolved, and one paragraph shows an unfinished placeholder.

## Reason for Change
Medium: the count error is a real inconsistency between a deployment chapter and its owner, and the cause (the count is repeated in five places) will recur; the other items are cosmetic.

## Implementation Intent
- Remove the number: in each of the five documents write `its per-store attributes` and keep the link to `docs/41_db/db_08_active_databases.md`, which lists them. If the owner prefers to keep a number, change `docs/90_deployment/deployment_01_deployment.md` to six and leave the other four.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`: replace `(Plan UNK-04)` by `(an open owner decision)` or delete the parenthesis if the sentence stands without it.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`: replace `tracked under UNK-01` by `an owner decision that is not made yet`, and delete the `{defer ...}` placeholder; make the `rpo_seconds` row at line 201 consistent in the same way.

## Target Files or Areas
- `docs/90_deployment/deployment_01_deployment.md`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

## Required Changes
- Re-read each sentence first and confirm each finding at edit time (line numbers are as of the review).
- Apply the rewordings; check that no other document cites `UNK-01` or `UNK-04`.

## Constraints
- Documents in English; no file rename; no code or ADR change.
- Do not decide the drill cadence; the issue only removes the dangling reference.

## Acceptance Criteria
- `rg -n "per-store attributes" docs` shows no document stating a number that differs from `docs/41_db/db_08_active_databases.md` (or none states a number).
- `rg -n "UNK-0[14]|\{defer" docs/41_db` returns nothing.
- `uv run python tools/check_docs_structure.py "docs/41_db/*.md"`, `uv run python tools/check_docs_consistency.py --domain db`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
The five documents above.

## Out of Scope
- The retention thresholds and `outbox_*` keys of `config/eventbus.toml`, which `eventbus_07` intentionally leaves to `scripts/eventbus/config.py`.
- The logging inventory in `shared_03_01` (issue shareddoc001).

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "per-store|UNK-01"` shows archived items only).

## Unresolved Questions
- Whether an owner decision on the drill cadence exists elsewhere is 不明; `docs/00_governance/governance_03_issue-and-uncertainty-management.md` has no entry for it.

## AI Implementation Instruction
Edit the five documents only. Prefer deleting the number to correcting it.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-134341
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
