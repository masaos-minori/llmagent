## Goal

Adapt the control-API unit module to the injected-handle seam and add the two tests that pin the invariant: a handle-count test for the production bootstrap order and a no-handle 503 test (REQ-004, a test asserts the single-handle invariant and the no-handle branch is covered).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The new `configure_control(token, store, server_name)` shape comes from document 01 of this Plan; the production call site from document 02.
- The counting test runs the bootstrap pair directly (configure_dedup + configure_control) rather than a full `run_http`, because `run_http` needs uvicorn/app assembly the module does not patch; the pair is the exact production order the Plan pins (`scripts/mcp_servers/server.py:384` then `:405`).

## Design decisions

- Count `open_dedup_store` by replacing the `open_dedup_store` binding in `mcp_servers.dispatch` with a counting stub before the bootstrap pair runs; the stub returns a real store so both states stay consistent (AC-1).
- The no-handle test calls `configure_control(CONTROL_TOKEN, None, SERVER)` after `_setup` and asserts 503 `store_unavailable` with a configured token (AC-4, the changed branch).

## Alternatives considered
N/A: patching `shared.mcp_dedup.open_dedup_store` globally was rejected — the dispatcher module imports the name directly (`scripts/mcp_servers/dispatch.py`), so the patch must target the consumer binding.

## Implementation
### Target file
`tests/mcp_servers/test_call_state_api.py`

### Procedure
Update the two `configure_control` call sites, then add the counting and no-handle tests; existing pins are not edited.

### Method
- In `_setup` (`tests/mcp_servers/test_call_state_api.py:51-70`, drifted from the cited `:61-70`; Step 3a verification): after `store = open_dedup_store(config)`, inject it — `control_api.configure_control(CONTROL_TOKEN, store, SERVER)` (previously `:68` passed the config and control opened a second handle).
- In the empty-token pin (`tests/mcp_servers/test_call_state_api.py:161-170`): replace the `_config(...)` argument with an opened handle (`open_dedup_store(_config(...))` passed as the store argument); the 401 assertion stays identical.
- Add `test_production_bootstrap_opens_one_handle` (new): monkeypatch `mcp_servers.dispatch.open_dedup_store` with a counting stub, run `configure_dedup(config)` then `configure_control(CONTROL_TOKEN, dispatch.dedup_store_and_config()[0], SERVER)`, assert the stub was called exactly once and `control_api`'s store is the same object `dedup_store_and_config()` returns.
- Add `test_no_handle_closes_control_paths` (new): with a configured token and `None` store, GET `/v1/call_state/{key}` returns 503 with the `store_unavailable` error code.

### Details
- The module already resets control state per test (`_setup` docstring at `tests/mcp_servers/test_call_state_api.py:61-70`); the new tests follow the same reset pattern (Plan Design, no fixture shared across modules).
- Auth pins `tests/mcp_servers/test_call_state_api.py:141-170` and the created-epoch pin `:390-399` stay green without edit (AC-3).

## Compatibility considerations

- Existing test names, pins, and helper signatures are unchanged apart from the two call-site edits required by the seam change (REQ-004 scope).

## Security considerations
N/A: test-side only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_call_state_api.py` (Plan Validation plan row 1).
- diff-cover reaches `--fail-under=90` on the changed `scripts/` lines: this file's counting test covers the injected-handle path and the no-handle test covers the closed-control-path branch (Plan Tests).

## Completion criteria

- AC-1 and AC-4 hold: exactly one `open_dedup_store` call in the bootstrap pair, control reads use the injected object, and the no-handle case answers 503 `store_unavailable`; all pre-existing tests pass without edit.

## Out of Scope

- The production seam and call site (documents 01/02) and the integration child script (document 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-150154 | 20261222-150428 | Files: tests/mcp_servers/test_call_state_api.py Files: tests/mcp_servers/test_call_state_api.py; 3b: _setup citation drift :61-70->:51-70; conftest autouse fixture resets dispatch globals, so the counting test needed no in-test dispatch-state reset (same reset pattern via the fixture); targeted run green 25/25 after docs 01-03 landed |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-150639 | 20261222-152426 | fast gates Pass on changed file (ruff format/check, mypy); targeted run 25/25 green; confirmed the 01 red-window attribution: 503 came from call sites passing config, green once 02/03 landed; batch full run Pass (second attempt, flaky first run) |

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
- **Requirement ID**: REQ-004 (a test asserts the single-handle invariant; the no-handle branch is covered)
- **Source issue**: `issues/done/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104835
- **Related target files**: `tests/mcp_servers/test_call_state_api.py`
