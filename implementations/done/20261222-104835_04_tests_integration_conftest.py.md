## Goal

Make the embedded control-API child script open its own store handle and inject it into `configure_control`, so the child process keeps working after the seam change (REQ-001, one handle per process — the child has no dispatcher, so its one handle is the opened one; REQ-004, the integration no-handle case stays covered).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The new `configure_control(token, store, server_name)` shape comes from document 01 of this Plan.
- The child process has no dispatcher (consumer scan finding recorded in the Plan Background: this file was not in the Issue's target list), so opening the handle in the script is the only route.

## Design decisions

- The no-config case (`config_json == "none"`) maps directly to the `None` store argument: `store = None if config_json == "none" else open_dedup_store(DedupStoreConfig(**json.loads(config_json)))`, preserving X16's 503 path (Plan Background: `_wait_for_control_api` still sees 503 for the no-handle case).

## Alternatives considered
N/A: giving the child a fake dispatcher was rejected — the script's whole point is a control plane with no dispatcher in the process.

## Implementation
### Target file
`tests/integration/conftest.py`

### Procedure
Adjust the embedded `_CONTROL_API_CHILD_SCRIPT` script for the handle parameter; nothing else in the file changes.

### Method
- In the script text (`tests/integration/conftest.py:298-329`): extend the `from shared.mcp_dedup import DedupStoreConfig` line with `open_dedup_store`; replace the `config` variable with a `store` variable opened as in the Design decision; pass it at the `configure_control(token, store, server_name)` call site (`tests/integration/conftest.py:326`).

### Details
- Store-open failure in the child now surfaces as an unhandled exception in the script instead of a refusal inside `configure_control` (Plan Risks, mitigation 4): no test asserts the old location (`tests/integration/test_call_state_matrix_across_processes.py:480-506` X15 uses its own script; `:519` X16 uses `config_json="none"`), so X16 is the check.
- The readiness probe `_wait_for_control_api` (`tests/integration/conftest.py:332-341`) keeps its 404/503 acceptance unchanged.

## Compatibility considerations

- `tests/integration/test_call_state_matrix_across_processes.py` and `tests/integration/test_call_state_crash_injection_across_processes.py` run without edit (Plan Design, predictable fallout).

## Security considerations
N/A: test fixture only; token handling unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/integration/test_call_state_matrix_across_processes.py` — child opens and injects one handle; X16 no-handle 503 green (Plan Validation plan row 3).

## Completion criteria

- The control-API child serves with exactly one opened handle, and X16 still observes 503 `store_unavailable` for the `config_json="none"` case.

## Out of Scope

- The production seam and call site (documents 01/02) and the unit test module (document 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-150438 | 20261222-152426 | Files: tests/integration/conftest.py child script now opens/injects store; no-name pins verified: conftest import line was the only 'config' name use outside its own scope; X16 config_json=none path preserved as store=None |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-150639 | 20261222-152426 | fast gates Pass (ruff format/check, mypy, check_conftest_integrity Pass); integration run per procedure's explicit scope: matrix 14/14 green incl X16 503 store_unavailable; batch full suite run once at batch end: Pass (second attempt; first Fail not reproducible, flaky) |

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
- **Requirement ID**: REQ-001 (one store handle per process on the bootstrap path), REQ-004 (the integration no-handle case stays covered)
- **Source issue**: `issues/done/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104835
- **Related target files**: `tests/integration/conftest.py`
