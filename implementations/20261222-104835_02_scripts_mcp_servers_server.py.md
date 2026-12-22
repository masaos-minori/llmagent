## Goal

Make `run_http` inject the dispatcher's store handle into `configure_control` so the server process holds one dedup store handle instead of two (REQ-001, one store handle per server process; REQ-003, control-plane semantics unchanged including the fail-closed `None` case).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `configure_control`'s handle parameter shape comes from document 01 of this Plan (same pass, earlier `seq`).
- Overlap on this file with the other batch plans is compatible (Plan 003's and Plan 004's recorded judgments): plan 001 (landed, `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`) changed only `_enforce_startup_posture_gate` and the `__main__` blocks; plan 003 later moves the gate call earlier inside `run_http` without touching this call site; plan 004 later writes only the `MCPServer` and `run_http` docstrings. This document changes only the `configure_control` call line, one import name, and the adjacent reconciler comment.

## Design decisions

- Use the existing read-only accessor `dispatch.dedup_store_and_config()` (Plan Design: `_dedup_context()` is forbidden here because it records the `not_configured` audit start state and warns).
- Read the handle at the `configure_control` call site (`scripts/mcp_servers/server.py:405`), after `configure_dedup` has run at `scripts/mcp_servers/server.py:384`, so the handle and config states are identical to what the dispatcher holds.

## Alternatives considered
N/A: opening the handle separately inside the control plane was the pre-change shape and is what this Plan removes.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
Add one name to the existing `mcp_servers.dispatch` import block, pass the handle at the `configure_control` call, and correct the adjacent reconciler comment.

### Method
- Extend `from mcp_servers.dispatch import (...)` (`scripts/mcp_servers/server.py:375-379`) with `dedup_store_and_config`.
- Change `configure_control(control_token, dedup_cfg, self.server_name)` at `scripts/mcp_servers/server.py:405` to `configure_control(control_token, dedup_store_and_config()[0], self.server_name)`.
- In the reconciler-bootstrap comment directly below (`scripts/mcp_servers/server.py:406-412`), reword the clause "the store handle `configure_control` just opened" to name the injected handle (the comment describes this exact call and would otherwise state removed behavior).

### Details
- Fail-closed case preserved by construction: when `own_data` is `None` (`scripts/mcp_servers/server.py:386-392`), `configure_dedup` never ran, `dedup_store_and_config()` returns `(None, None)`, and `configure_control` closes the control paths with one warning (REQ-003).
- `dedup_cfg` stays used by nothing else at this point in `run_http` only where the Plan leaves it; the variable itself is kept because the surrounding bootstrap keeps its shape (no unrelated cleanup).

## Compatibility considerations

- No new import edge: `mcp_servers.server → mcp_servers.dispatch` already exists (Plan Design; `.importlinter` KEPT).
- `created_epoch_for` consumers (the reconciler registration at `scripts/mcp_servers/server.py:406-412`) read the same handle after injection; their behavior is unchanged (REQ-003).

## Security considerations
N/A: token and error-code handling are untouched; only the store handle source changes (REQ-003).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_call_state_api.py` — the counting test from document 03 covers this call site (Plan Validation plan row 1).
- `uv run python tools/run_validation_gates.py` (fast mode) and `uv run lint-imports`; diff-cover reaches `--fail-under=90` on the changed lines (`rules/toolchain.md` section 7).

## Completion criteria

- The production bootstrap path creates exactly one store handle: `configure_control` receives `dedup_store_and_config()[0]`, and the no-handle case still closes the control paths.

## Out of Scope

- The `configure_control` seam itself (document 01), the test changes (documents 03/04), and plans 003/004's gate-call move and docstring lists.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | No test-file change in this document |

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
- **Requirement ID**: REQ-001 (one store handle per server process), REQ-003 (control-plane semantics unchanged)
- **Source issue**: `issues/done/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104835
- **Related target files**: `scripts/mcp_servers/server.py`
