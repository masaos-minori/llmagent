## Goal
- Return `format_iso_utc(expires)` from `lease_expires_from()` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the return statement of `lease_expires_from()` and one import. Signature and output unchanged.

## Assumptions
- Execution order across this Plan's procedures: 02 first (its companion tests are written first and run red against the missing helper, then the helper is added and they go green), then 03, 04 (workflow package), then 05, 06; one commit. The flowrev002 Plan (attempt and lease merge) follows this one so the relocated `lease_expires_from()` already uses the helper.
- Step 3a re-run at HEAD: the four literal sites and `now_iso()` are unchanged; the session summary line is now at `session_persister.py` line 405 (the Plan said 410); locate by content. Overlap judgments (Step 2): the flowrev001, 002, 003, 006, 010, 012 and other workflow Plans edit other functions of `attempt_ops.py` and `state_store.py`; compatible, locate by content.


## Design decisions
- Use the shared helper; keep the produced string byte-identical.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/attempt_ops.py`

### Procedure
1. Import the helper. 2. Replace the expression. 3. Run the tests.

### Method
- Add `format_iso_utc` to the `shared.json_utils` imports; `return format_iso_utc(expires)`.

### Details
- `timedelta` stays imported (still used).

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
| 1 | Import the helper and replace the expression | Pending | — | — | |
| 2 | Run the tests and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-135105_flowrev005_own-iso-timestamp-format.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202059_flowrev005_own-iso-timestamp-format.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191618
- **Related target files**: `scripts/agent/workflow/attempt_ops.py`
