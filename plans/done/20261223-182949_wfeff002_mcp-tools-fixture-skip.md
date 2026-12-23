## Goal
- A server that exits during startup is skipped at once, with its cause in the skip message.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The servers, other MCP test files, module-scoped sharing, dummy credentials.
- **Dependencies**: N/A: none.

## Background
`shell` stops because `firejail` is not in `PATH`; `cicd` stops at the security posture gate (`server.github_credential:auth_token_missing`). Both are host conditions.

## Problem
The fixture polls `/health` for 15 s although the `shell` and `cicd` processes exit with code 1 after about 1 s.

## Reason for Change
Four setups waste about 61 s of a 63.7 s test file and hide the cause.

## Implementation Intent
Check `proc.poll()` in the health wait and report the last stderr line.

## Requirements
- `REQ-001`: The health wait returns as soon as the server process has exited.
- `REQ-002`: The skip message carries the last stderr line of an exited server.
- `REQ-003`: Every started subprocess is still reaped, and the port-in-use skip stays.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/file/test_mcp_tools_validation.py` | Modify `_wait_for_health` and the `mcp_server` fixture. | The wait ignores process exit. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tests/mcp_servers/file/test_mcp_tools_validation.py` `_wait_for_health`, `mcp_server`, `_terminate_process` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174401_wfeff002_mcp-tools-fixture-skip.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A run of the file shows no setup over 5 s for a server that cannot start.
- `AC-2` (`REQ-002`): On this host the file still reports 3 passed and 4 skipped, and each skip names its cause.
- `AC-3` (`REQ-003`): Every started subprocess is reaped.

## Tests
- `REQ-001`: a test starts a short-lived Python process and asserts that the wait returns early.
- `REQ-002`, `REQ-003`: run the file with `-rs --durations=10`.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/file/test_mcp_tools_validation.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |

## Design
`_wait_for_health` takes the `Popen` object and stops when `poll()` is not `None`. After `_terminate_process`, read the captured stderr of an exited process. The `port` check and the yield path stay. A start cache or module scope adds state for a saving of about 1 s, so neither is used.

## Implementation steps
1. **Phase 1: Add the exit check, the stderr line, and the early-exit test**
   - [ ] Add the exit check, the stderr line, and the early-exit test (REQ-001, REQ-002, REQ-003; `tests/mcp_servers/file/test_mcp_tools_validation.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/file/test_mcp_tools_validation.py` | Unit | `uv run pytest tests/mcp_servers/file/test_mcp_tools_validation.py -q -rs --durations=10` | pass | 3 passed, 4 skipped, 63.67 s |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: Reading stderr of a still-running server blocks. → **Mitigation**: read only after the process has been terminated; likelihood low.
- **Risk**: A slow but healthy server is affected. → **Mitigation**: the 15 s ceiling is unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the exit check, the stderr line, and the early-exit test | Completed | — | 20261223-190340 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185612_01_tests_mcp_servers_file_test_mcp_tools_validation.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174401_wfeff002_mcp-tools-fixture-skip.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-182949
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `tests/mcp_servers/file/test_mcp_tools_validation.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `tests/mcp_servers/file/test_mcp_tools_validation.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/file/test_mcp_tools_validation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/file/test_mcp_tools_validation.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/file/test_mcp_tools_validation.py` | Derived from confirmed evidence |
| REQ-003 | Constraints | `tests/mcp_servers/file/test_mcp_tools_validation.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/file/test_mcp_tools_validation.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185612 -->
