## Goal
Remove the obsolete `F401` marker, move `orjson` to the module import block, and give the one remaining deferred import (`eventbus.db_conn`) its true justification in `scripts/eventbus/route_helpers.py` (REQ-001, REQ-006), with no behavior change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 (Plan): the deferred `orjson` import has no startup-cost reason; `orjson` is a declared dependency (`pyproject.toml:13`) and a top-level import is already used by sibling modules.
- The `db_conn` import stays deferred: `tests/eventbus/test_eventbus_route_helpers_metrics.py:205,224` replaces `eventbus.db_conn.get_db_lock`, and moving the import broke 2 tests in the Plan's probe.
- Overlap judgment (`tools/check_plan_target_overlaps.py`): the only overlap is `rules/coding.md` with the Plan testmypy001; it does not touch this file.
- Order: rows 01 to 03 are implemented before row 04, so no allowlist entry is removed before its file is clean.
- This is a `scripts/` file: it reaches the running service only after `skills/deploy/SKILL.md`; implementing does not deploy.

## Design decisions
- Delete a marker only where `uv run ruff check --select F401,F821` is clean without it (measured in the Plan's Step 2); keep and justify where a test seam needs the deferral.
- The justification states the real reason (the test seam), not a generic one.

## Alternatives considered
- Access `db_conn.get_db_lock()` as a module attribute at module level: also keeps the seam, but edits more lines than a justified deferral. Rejected for size.

## Implementation
### Target file
`scripts/eventbus/route_helpers.py`
### Procedure
1. Delete `  # noqa: F401` from the `EventBroker` import under `TYPE_CHECKING` (`:15`).
2. Move `import orjson` from `_row_to_dict` (`:217`) to the module import block and delete its marker.
3. Keep `from eventbus.db_conn import (get_db_lock, is_shutting_down)` inside `run_with_db_lock` (`:171`) and replace its marker with a justified one.
### Method
Edit in place. Re-sort the import block with `uv run ruff check --select I --fix <file>` (isort groups third-party `orjson` with `fastapi` and `prometheus_client`). The justified marker form is `# noqa: PLC0415 — resolved at call time so tests can replace eventbus.db_conn.get_db_lock`; `E501` is ignored in `pyproject.toml`, and `ruff format` keeps the comment on the `from` line.
### Details
- Before: `from eventbus.broker import EventBroker  # noqa: F401`; after: the same line without the marker.
- Before: `    import orjson  # noqa: PLC0415` plus a blank line inside `_row_to_dict`; after: no import there, `import orjson` at module level.
- Before: `from eventbus.db_conn import (  # noqa: PLC0415`; after: `from eventbus.db_conn import (  # noqa: PLC0415 — resolved at call time so tests can replace eventbus.db_conn.get_db_lock`.
- Do not change any other line; `run_with_db_lock`'s body and signature are unchanged.

## Compatibility considerations
No public interface changes; the module's names and behavior are the same. Importing `orjson` at module load is safe because it is a declared dependency imported elsewhere in `scripts/eventbus`.

## Security considerations
N/A: a comment and import-position change in a deployed module; no input, trust boundary or credential is touched.

## Rollback considerations
N/A: revert the commit (and redeploy if it was deployed).

## Validation plan
- `uv run pytest tests/eventbus -q -n logical` (all tests of the suite must pass; the Plan's baseline count is 765), including `tests/eventbus/test_eventbus_route_helpers_metrics.py`.
- `uv run python tools/check_suppression_justification.py --allowlist <empty file>` reports no finding for this file.
- `uv run ruff check <file>`, `uv run ruff format --check <file>` and `uv run mypy --no-namespace-packages <file>` are clean.
- `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts.

## Completion criteria
- `rg -n 'F401|PLC0415' scripts/eventbus/route_helpers.py` shows only the justified `db_conn` marker.
- The validation plan passes; no other line of the file differs in the diff.

## Out of Scope
The `db_conn` import's design, any other file, deploying.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-200650 | 20261225-200650 | Files: scripts/eventbus/route_helpers.py; docs: N/A (no docs/00_index.md task-scope row) |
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
- **Requirement ID**: REQ-001, REQ-006
- **Source issue**: issues/20261225-164932_allowhold001_held-allowlist-entries-stale.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174059_allowhold001_held-allowlist-entries-stale.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194051
- **Related target files**: `scripts/eventbus/route_helpers.py`
