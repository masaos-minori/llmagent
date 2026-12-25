## Goal
- Remove the test-only `ShellService` check methods.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Argument contracts and CWD rules.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`rg '_check_command|_resolve_cwd' scripts` finds only the definitions and a docstring in `shell_execution_plan.py` that says both paths call `_check_command`. `_validate_arg_shape` is a one-line wrapper of `check_argument_shape` that exists for these two callers.

## Reason for Change
See the source Issue.

## Implementation Intent
Tests call `normalize_vector` with `check_argument_shape`, and `resolve_plan_cwd`; delete `_check_command`, `_resolve_cwd`, `_validate_arg_shape`.

## Requirements
- `REQ-001`: Every accept and reject case keeps its exception type and reason code; the plan stage order is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_service.py` | Delete `_check_command` and `_resolve_cwd`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/shell/shell_service.py` `_check_command` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py` | Verified |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Delete `_validate_arg_shape`; fix the docstring. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/shell/shell_execution_plan.py` `_validate_arg_shape` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_preview_plan_parity.py` | Verified |
| `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/shell/test_shell_mcp_service.py` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Every accept and reject case keeps its exception type and reason code; the plan stage order is unchanged. `uv run pytest tests/mcp_servers/shell -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/shell -q`.

## Documentation Impact
N/A: internal cleanup.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- `build_execution_plan` calls `check_argument_shape` directly.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/shell/shell_execution_plan.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan and update `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py` (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/shell -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A test weakens. → **Mitigation**: Only the call target changes; case count is compared.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-225309 | 20261225-225309 |  |
| 2 | Phase 2 | Completed | 20261225-225309 | 20261225-225309 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-225147_01_scripts_mcp_servers_shell_shell_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-225147_02_scripts_mcp_servers_shell_shell_execution_plan.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210916_shellcheck001_remove-the-test-only.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-223857
- **Evidence revision**: 0000000000000000000000000000000000000000
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/shell/shell_execution_plan.py`, `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_service.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_execution_plan.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | 2 | AC-1 | `tests/mcp_servers/shell/test_shell_command_arg_contract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 2 | AC-1 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-225147 -->
