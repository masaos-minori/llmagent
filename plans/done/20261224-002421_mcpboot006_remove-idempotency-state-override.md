## Goal
- The idempotency key is read from the request header only.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- `rg -n 'state.idempotency_key' scripts/mcp_servers` finds no setter; a test mock is the only injection.

## Problem
Dead precedence rule.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the `request.state` override that nothing sets.

## Requirements
- `REQ-001`: `extract_request_context` and the idempotency middleware read the key from `X-Idempotency-Key` only.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: read `idempotency_key` from the header in the middleware and `extract_request_context` and fix the comments. | No code sets the state value. | REQ-001; AC-1 | rg 'state.idempotency_key' scripts (checked in Step 2) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify: expect the header key in the execution-context test while keeping the state request id. | The test injects the removed override. | REQ-001; AC-1 | state idempotency_key 'key-state' (checked in Step 2) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/control_api.py` | Sets only request_id on state | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A request carrying a different `request.state.idempotency_key` yields the header value.

## Tests
- `tests/mcp_servers/test_mcp_server_base.py`

## Documentation Impact
None.

## Assumptions
- No server or middleware outside `scripts/mcp_servers` sets the state value.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low | N/A | N/A | rsynced |

## Design
The request-id precedence is unchanged.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/mcp_servers/test_mcp_server_base.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A mock request relied on the state value → **Mitigation**: Full suite run

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-022110 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004101_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235346_mcpboot006_remove-idempotency-state-override.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002421
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004101 -->
