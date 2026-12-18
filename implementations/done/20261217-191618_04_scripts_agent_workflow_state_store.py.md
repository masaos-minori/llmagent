## Goal
- Compute the event retention cutoff of `purge_finished_workflow_events()` with `format_iso_utc` (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `cutoff` expression and one import. `datetime`, `UTC`, `timedelta` imports stay (used in `_classify_running_attempts`).

## Assumptions
- Execution order across this Plan's procedures: 02 first (its companion tests are written first and run red against the missing helper, then the helper is added and they go green), then 03, 04 (workflow package), then 05, 06; one commit. The flowrev002 Plan (attempt and lease merge) follows this one so the relocated `lease_expires_from()` already uses the helper.
- Step 3a re-run at HEAD: the four literal sites and `now_iso()` are unchanged; the session summary line is now at `session_persister.py` line 405 (the Plan said 410); locate by content. Overlap judgments (Step 2): the flowrev001, 002, 003, 006, 010, 012 and other workflow Plans edit other functions of `attempt_ops.py` and `state_store.py`; compatible, locate by content.


## Design decisions
- Use the shared helper; keep the produced string byte-identical.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Import the helper. 2. Replace the expression. 3. Run the tests.

### Method
- Add `format_iso_utc` to the `shared.json_utils` import; `cutoff = format_iso_utc(datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC))`.

### Details
- The deleted rows and the logged cutoff are unchanged.
- Executed at HEAD, located by content (`state_store.py` 378-380 matches the Plan citation). The `shared.json_utils` import keeps `parse_iso_utc`, which the module still uses elsewhere; `datetime`, `UTC`, `timedelta` stay for `_classify_running_attempts()`.
- Step 5 documentation: `docs/00_index.md` has no task-scope mapping for `scripts/agent/workflow/state_store.py`, so no `docs/` change; `tools/generate_reference_table.py --check` passes.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_json_utils.py tests/agent/workflow tests/agent/test_session_persister.py tests/agent/test_diagnostic_store.py -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The literal is gone from the file and the existing tests pass unmodified.

## Out of Scope
- Other statements of the file; other timestamp formats.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import the helper and replace the expression | Completed | 20261218-122432 | 20261218-122432 | Literal replaced by the helper call; parse_iso_utc and the datetime/UTC/timedelta imports kept. |
| 2 | Run the tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-122432 | 20261218-122432 | Retention tests pass unmodified; full sequence run once for the batch. |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-135105_flowrev005_own-iso-timestamp-format.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202059_flowrev005_own-iso-timestamp-format.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191618
- **Related target files**: `scripts/agent/workflow/state_store.py`
