## Goal
- Remove the unused members and parameters of the HTTP lifecycle collaborators.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The record registry, the SIGINT guard, startup failure handling.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
- `wait_exited` duplicates `_wait_for_group_exit`; `shutdown_all` parameters, the stderr handle return, `open_log` `cfg` and `clear` are unused in production.

## Reason for Change
See the source Issue.

## Implementation Intent
Every `wait_exited` behavior already has a `terminate_with_timeout` test: resolved group (`test_killpg_targets_resolved_group_when_pid_differs`), deadline (`test_clamped_window_still_sends_sigterm_and_sigkill`), interrupt (`test_requested_interrupt_ends_the_waits_and_still_kills`), exited unreaped child (`test_child_exiting_on_sigterm_is_detected_promptly`). The tests are deleted, not moved. The launcher keeps storing the handle in `stderr_files`.

## Requirements
- `REQ-001`: Remove `wait_exited` and `clear`; `shutdown_all` uses `manager.process_terminator`; SIGTERM/SIGKILL sequence, deadlines and interrupt handling are unchanged.
- `REQ-002`: `create_and_validate_proc` returns only the process and `open_log` takes only the server key; key validation and log permissions are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_process_terminator.py` | Delete `wait_exited`; modify the poll comment. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/http_lifecycle_process_terminator.py` `wait_exited` called by tests only (checked in Step 2) | `tests/agent/test_http_lifecycle_process_terminator.py` | Verified |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Modify `shutdown_all` parameters. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/http_lifecycle_shutdown_coordinator.py` `terminator`, `fields` have no caller (checked in Step 2) | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Verified |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify the return value and the `open_log` call. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/agent/http_lifecycle_subprocess_launcher.py` `return proc, stderr_fh` (checked in Step 2) | `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify the `create_and_validate_proc` caller. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/agent/http_lifecycle.py` `proc, stderr_fh = await` never reads `stderr_fh` (checked in Step 2) | N/A | Verified |
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Modify `open_log`; delete `clear`. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/agent/http_lifecycle_stderr_log_manager.py` `open_log`, `clear` (checked in Step 2) | `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_lifecycle.py` | Verified |
| `tests/agent/test_http_lifecycle_process_terminator.py` | Delete the `wait_exited` tests. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/test_http_lifecycle_process_terminator.py` four `wait_exited` tests (checked in Step 3) | itself | Verified |
| `tests/agent/test_http_lifecycle_integration.py` | Modify launcher mocks. | REQ-002 requires it. | REQ-002 / AC-2 | `tests/agent/test_http_lifecycle_integration.py` patches `create_and_validate_proc` (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify the launcher fake. | REQ-002 requires it. | REQ-002 / AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` patches `create_and_validate_proc` (checked in Step 3) | itself | Verified |
| `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Modify `open_log` calls; delete `clear` tests. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` `class TestClear` (checked in Step 3) | itself | Verified |
| `tests/agent/test_lifecycle.py` | Modify the `open_log` fake. | REQ-002 requires it. | REQ-002 / AC-2 | `tests/agent/test_lifecycle.py` `patched_open_log` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Remove `wait_exited` and `clear`; `shutdown_all` uses `manager.process_terminator`; SIGTERM/SIGKILL sequence, deadlines and interrupt handling are unchanged. All HTTP lifecycle tests pass; `rg -w wait_exited scripts tests` finds nothing.
- `AC-2` (`REQ-002`): `create_and_validate_proc` returns only the process and `open_log` takes only the server key; key validation and log permissions are unchanged. All HTTP lifecycle tests pass; `rg -w wait_exited scripts tests` finds nothing.

## Tests
- `REQ-001`: All HTTP lifecycle tests pass; `rg -w wait_exited scripts tests` finds nothing.
- `REQ-002`: All HTTP lifecycle tests pass; `rg -w wait_exited scripts tests` finds nothing.

## Documentation Impact
N/A: no prose or generated reference lists these signatures; `generate_reference_table.py --check` confirms.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_process_terminator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_process_terminator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_integration.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B.
- Every `wait_exited` behavior already has a `terminate_with_timeout` test: resolved group (`test_killpg_targets_resolved_group_when_pid_differs`), deadline (`test_clamped_window_still_sends_sigterm_and_sigkill`), interrupt (`test_requested_interrupt_ends_the_waits_and_still_kills`), exited unreaped child (`test_child_exiting_on_sigterm_is_detected_promptly`). The tests are deleted, not moved. The launcher keeps storing the handle in `stderr_files`.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_stderr_log_manager.py`, `tests/agent/test_http_lifecycle_process_terminator.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_lifecycle.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent -n logical -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A mock still returns a tuple and the test passes vacuously. → **Mitigation**: Update every `create_and_validate_proc` patch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-222709 |  |
| 2 | Phase 2 | Completed | 20261225-222736 | 20261225-222736 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-221407_01_scripts_agent_http_lifecycle_process_terminator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221407_02_scripts_agent_http_lifecycle_shutdown_coordinator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221407_03_scripts_agent_http_lifecycle_subprocess_launcher.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221407_04_scripts_agent_http_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221407_05_scripts_agent_http_lifecycle_stderr_log_manager.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210328_lcsurf001_remove-unused-lifecycle-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-221322
- **Evidence revision**: 4c886ee7a2d5aae395f0e1d5813a2f67e7faf283
- **Related target files**: `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_stderr_log_manager.py`, `tests/agent/test_http_lifecycle_process_terminator.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_lifecycle.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_process_terminator.py` | 1 | AC-1 | `tests/agent/test_http_lifecycle_process_terminator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_shutdown_coordinator.py` | 1 | AC-1 | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_subprocess_launcher.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_stderr_log_manager.py` | 1 | AC-1 | `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_stderr_log_manager.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_http_lifecycle_process_terminator.py` | 1 | AC-1 | `tests/agent/test_http_lifecycle_process_terminator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_http_lifecycle_integration.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_startup_mcp_lifecycle.py` | 1 | AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | 1 | AC-1 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_lifecycle.py` | 1 | AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-221407 -->
