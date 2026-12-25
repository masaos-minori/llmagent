## Goal
- Remove the names `dispatch.py` keeps only for test imports.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `dispatch_tool()` structure, `DispatchResult` exports, the `_duplicate_cache`/`_idem_now`/`_idem_store` imports.
- **Dependencies**: N/A: none (the unimplemented mcpsrv006 refactor touches other lines of the same files).

## Background
See the source Issue.

## Problem
Test-only remnants obscure ownership.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
`_is_side_effecting` returns `tool_name in ALL_SIDE_EFFECTING_TOOLS`, the same object the alias bound.

## Requirements
- `REQ-001`: `dispatch.py` no longer imports `_IDEMPOTENCY_CACHE_*` or defines `_write_tools`; `_is_side_effecting()` reads `ALL_SIDE_EFFECTING_TOOLS`.
- `REQ-002`: Side-effect membership, audit and idempotency gates and dedup behavior are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Modify: remove the two constant re-exports and `_write_tools`, adjust the re-export comment. | Test-only remnants obscure ownership. | `REQ-001`, `REQ-002` | import block and `_write_tools = ALL_SIDE_EFFECTING_TOOLS` with one use in `_is_side_effecting` (checked in Step 2) | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_http_transport.py` | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify: import the two constants from `mcp_servers.dedup_gate`. | It imports them from the dispatcher. | `REQ-001` | import list of `mcp_servers.dispatch` (checked in Step 2) | itself | Verified |
| `tests/shared/test_http_transport.py` | Modify: assert the transport set equals `ALL_SIDE_EFFECTING_TOOLS`. | It imports `_write_tools`. | `REQ-001`, `REQ-002` | `test_write_tools_mirror_dispatch_write_tools` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dedup_gate.py` | Owns the two constants; not modified. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n '_write_tools\b' scripts` finds nothing and `dispatch.py` imports neither idempotency cache constant.
- `AC-2` (`REQ-002`): Both test modules pass and the side-effect set equality stays asserted.

## Tests
`uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/shared/test_http_transport.py -q` (`REQ-002`).

## Documentation Impact
N/A: no document states the changed internals.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_http_transport.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
`_is_side_effecting` returns `tool_name in ALL_SIDE_EFFECTING_TOOLS`, the same object the alias bound.

## Implementation steps
1. **Phase 1: dispatch.py**
   - [ ] Update `scripts/mcp_servers/dispatch.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_mcp_dispatch.py**
   - [ ] Update `tests/mcp_servers/test_mcp_dispatch.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: test_http_transport.py**
   - [ ] Update `tests/shared/test_http_transport.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
**Unit**: reexports | **Phases**: 1, 2, 3 | **Reason**: removing the names breaks the test imports until both modules are re-pointed

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/shared/test_http_transport.py -q` | pass | Not run on host: full suite runs once at batch end; hand off to implementation |

## Risks
- **Risk**: The side-effect gate membership changes. → **Mitigation**: The alias and the constant are the same object; the gate tests in `test_mcp_dispatch.py` lock behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `dispatch.py` | Completed | — | 20261225-190308 |  |
| 2 | Update `test_mcp_dispatch.py` | Completed | — | 20261225-190308 |  |
| 3 | Update `test_http_transport.py` | Completed | — | 20261225-190308 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-185542_01_scripts_mcp_servers_dispatch.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165155_dispcompat001_remove-dispatch-compat-reexports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-185442
- **Evidence revision**: 1f465d80d6fc6a86411235b5aa69c32424194d75
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_http_transport.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/mcp_servers/dispatch.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_http_transport.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/mcp_servers/dispatch.py` | 1 | AC-2 | `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_http_transport.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/mcp_servers/test_mcp_dispatch.py` | 2 | AC-1 | `tests/mcp_servers/test_mcp_dispatch.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/shared/test_http_transport.py` | 3 | AC-1 | `tests/shared/test_http_transport.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/shared/test_http_transport.py` | 3 | AC-2 | `tests/shared/test_http_transport.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-185542 -->
