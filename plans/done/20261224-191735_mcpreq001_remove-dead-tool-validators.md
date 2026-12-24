## Goal
- Only reachable handwritten validators remain and a non-list `argv` is rejected as a type error.

## Priority
Medium

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: Wiring `validate_args()` into other servers; command allowlist policy.
- **Dependencies**: N/A: none

## Background
`CallToolRequest.validate_args()` is called by the file, git, and web_search servers only.

## Problem
`_validate_shell_run` and `_validate_trigger_workflow` never run; the latter checks `workflow_id` while the model field is `workflow`; `fmt_run_command()` turns a string `argv` into characters.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Delete the two validators and pass `argv` to the model unchanged.

## Requirements
- `REQ-001`: The two unreachable validators no longer exist.
- `REQ-002`: A string `argv` is rejected by `ShellRunRequest` in the formatting path, and a valid list behaves as before.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/tool_validators.py` | Delete `_validate_shell_run` and `_validate_trigger_workflow` | No server that serves these tools calls `validate_args()` | REQ-001 | `validate_args()` callers are file, git, and web_search servers only (checked in Step 3) | `tests/mcp_servers/test_mcp_tool_validators.py` | Verified |
| `scripts/mcp_servers/shell/shell_service.py` | Modify `fmt_run_command()` | `tuple()` splits a string into characters | REQ-002 | `argv=tuple(args["argv"]),` (checked in Step 3) | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Verified |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify tests of the removed validators | They call validators that are removed | REQ-001 | `validate_tool_args("shell_run", ...)` and `"trigger_workflow"` cases (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify by adding a string `argv` test | The character-splitting case is uncovered | REQ-002 | no test passes a string `argv` to the formatting path (checked in Step 3) | `itself` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/shell_models.py` | `normalize_vector` and `ShellRunRequest` rules | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n '_validate_shell_run|_validate_trigger' scripts` finds nothing.
- `AC-2` (`REQ-002`): A test shows a string `argv` raising a validation error.

## Tests
- `REQ-001`: Model-level rejection of string, empty, and empty-token `argv`, and of a blank workflow name.
- `REQ-002`: A service test for the string `argv` case.

## Documentation Impact
N/A: no document names either validator (`rg` over `docs/`).

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/tool_validators.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/shell_service.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Low | N/A | N/A | None |

## Design
`normalize_vector` rejects a non-sequence, an empty vector, a non-string token, and an empty token; `TriggerWorkflowRequest` and the allowlist guards validate cicd inputs. The `git_commit` and `git_push` validators stay.

## Implementation steps
1. **Phase 1: Production**
   - [ ] Delete `_validate_shell_run` and `_validate_trigger_workflow` (`scripts/mcp_servers/tool_validators.py`; REQ-001)
   - [ ] Modify `fmt_run_command()` (`scripts/mcp_servers/shell/shell_service.py`; REQ-002)
2. **Phase 2: Tests**
   - [ ] Modify tests of the removed validators (`tests/mcp_servers/test_mcp_tool_validators.py`; REQ-001)
   - [ ] Modify by adding a string `argv` test (`tests/mcp_servers/shell/test_shell_mcp_service.py`; REQ-002)
3. **Phase 3: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: dead-validators | **Phases**: 1, 2 | **Reason**: tests call the removed validators

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py tests/mcp_servers/shell -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: `argv` missing from the arguments changes the error type → **Mitigation**: keep the current key access so a missing key behaves as before.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Production | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192202_01_scripts_mcp_servers_tool_validators.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192202_02_scripts_mcp_servers_shell_shell_service.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192202_03_tests_mcp_servers_test_mcp_tool_validators.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192202_04_tests_mcp_servers_shell_test_shell_mcp_service.py.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191428_mcpreq001_remove-dead-tool-validators.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191735
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/mcp_servers/tool_validators.py`, `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/tool_validators.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_tool_validators.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/shell/shell_service.py` | 1 | AC-2 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/test_mcp_tool_validators.py` | 2 | AC-1 | `tests/mcp_servers/test_mcp_tool_validators.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 2 | AC-2 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192202 -->
