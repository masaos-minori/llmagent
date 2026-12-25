## Goal
Move the two deferred imports of `scripts/eventbus/ack_route.py` to module level and drop their `# noqa: PLC0415` markers (REQ-002, REQ-006), with no behavior change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 (Plan): no startup-cost reason; `eventbus.delivery_repo` is already imported at module level in this file (`:19`) and `eventbus.dlq` imports cleanly with no cycle (the Plan's probe; `lint-imports` kept 10 contracts).
- Tests patch `eventbus.dlq` attributes by module object (`dlq._atomic_write`, `dlq.insert_outbox_row`), not the names this file imports, so a top-level `from eventbus.dlq import ...` does not change them; re-confirm with the suite.
- Overlap judgment (`tools/check_plan_target_overlaps.py`): the only overlap is `rules/coding.md` with the Plan testmypy001; it does not touch this file.
- Order: rows 01 to 03 are implemented before row 04, so no allowlist entry is removed before its file is clean.
- This is a `scripts/` file: it reaches the running service only after `skills/deploy/SKILL.md`; implementing does not deploy.

## Design decisions
- Add the names to the existing top-of-file imports rather than a second import site.
- Keep the call sites unchanged so the diff is imports only.

## Alternatives considered
N/A: the markers suppress nothing and no reason for the deferral exists, so moving is the only change that removes the entry.

## Implementation
### Target file
`scripts/eventbus/ack_route.py`
### Procedure
1. Add `ack_event_for_consumer` to the module-level `eventbus.delivery_repo` import (`:19`, next to `nack_event as _nack_event`).
2. Add `from eventbus.dlq import is_promotable, promote_single` to the module-level imports.
3. Delete the two function-level imports at `:88` and `:191` together with their markers and the blank line after each.
### Method
Edit in place, then `uv run ruff check --select I --fix <file>` and `uv run ruff format <file>` (isort keeps `import ... as` statements on their own lines).
### Details
- `:88` before: `        from eventbus.delivery_repo import ack_event_for_consumer  # noqa: PLC0415`; after: removed, the name comes from the module-level import.
- `:191` before: `        from eventbus.dlq import is_promotable, promote_single  # noqa: PLC0415`; after: removed.
- Do not change any call site, signature or other line.

## Compatibility considerations
No public interface change. Import order at application start changes by loading `eventbus.dlq` with `ack_route`; `eventbus.app` already loads `ack_route` at import, and `dlq` has no import of `ack_route`.

## Security considerations
N/A: a comment and import-position change in a deployed module; no input, trust boundary or credential is touched.

## Rollback considerations
N/A: revert the commit (and redeploy if it was deployed).

## Validation plan
- `uv run pytest tests/eventbus -q -n logical` (all tests of the suite must pass; the Plan's baseline count is 765), especially `tests/eventbus/test_eventbus_ack_nack.py` and `tests/eventbus/test_eventbus_dlq_promotion.py`.
- `uv run python tools/check_suppression_justification.py --allowlist <empty file>` reports no finding for this file.
- `uv run ruff check <file>`, `uv run ruff format --check <file>` and `uv run mypy --no-namespace-packages <file>` are clean.
- `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts.

## Completion criteria
- `rg -n 'PLC0415' scripts/eventbus/ack_route.py` reports nothing.
- The validation plan passes; the diff contains only import lines.

## Out of Scope
Any call-site or behavior change, other files, deploying.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-200650 | 20261225-200650 | Files: scripts/eventbus/ack_route.py; docs: N/A (no docs/00_index.md task-scope row) |
| 2 | Add or update tests per Validation plan | Completed | 20261225-200651 | 20261225-200651 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-200651 | 20261225-200651 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002, REQ-006
- **Source issue**: issues/20261225-164932_allowhold001_held-allowlist-entries-stale.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174059_allowhold001_held-allowlist-entries-stale.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194051
- **Related target files**: `scripts/eventbus/ack_route.py`
