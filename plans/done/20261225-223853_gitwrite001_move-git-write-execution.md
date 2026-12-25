## Goal
- Move git network write execution and remote authorization out of `format_output.py`.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Reconcile block merging, `format_checkout`.
- **Dependencies**: ordering below.
  - **Depends on**: issues/done/20261225-210915_gitdead001_remove-test-only-gitservice.md | phase all | same files

## Background
See the source Issue.

## Problem
`remote_identity`, `_authorize_remote`, `_run_git_write`, `_terminate_group`, `_fast_forward_ancestor`, `format_pull` and `format_push` are security and process-control code inside the formatting module.

## Reason for Change
See the source Issue.

## Implementation Intent
Pin authorization-before-subprocess and check order in tests, then move the functions unedited into `remote_write.py`; no re-export.

## Requirements
- `REQ-001`: `remote_identity`, `_authorize_remote`, `_run_git_write`, `_terminate_group`, `_fast_forward_ancestor`, `format_pull` and `format_push` live unedited in the new module with the same checks in the same order.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/remote_write.py` | Create the network-write module from the moved functions. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/format_output.py` `_run_git_write` (checked in Step 2) | `tests/mcp_servers/git/test_git_live_enforcement.py` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Delete the moved functions and unused imports. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/format_output.py` `format_pull` (checked in Step 2) | `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/mcp_servers/git/git_service.py` | Import pull/push from the new module. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/git_service.py` `format_push` (checked in Step 2) | `tests/mcp_servers/git/test_mcp_git.py` | Verified |
| `scripts/mcp_servers/git/write_reconciliation.py` | Name the new caller module in docstring and comment. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/write_reconciliation.py` `query_remote_ref_shas` (checked in Step 2) | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Name the new module for moved functions. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` cites `format_pull()` (checked in Step 2) | N/A: docs | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Name the new module for moved functions. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/22_mcp/mcp_04_05_git.md` cites `_run_git_write` (checked in Step 2) | N/A: docs | Verified |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Name the new module for moved functions. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` remote identity paragraph (checked in Step 2) | N/A: docs | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/git/test_format_output.py` (checked in Step 2) | `tests/mcp_servers/git/test_format_output.py` | Verified |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/git/test_git_write_postconditions.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_write_postconditions.py` | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/git/test_git_security_compliance.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/git/test_git_service_dispatch.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `remote_identity`, `_authorize_remote`, `_run_git_write`, `_terminate_group`, `_fast_forward_ancestor`, `format_pull` and `format_push` live unedited in the new module with the same checks in the same order. `uv run pytest tests/mcp_servers/git -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/git -q`.

## Documentation Impact
ADR-012 and the two MCP git documents name the new module.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/remote_write.py` | Create | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/format_output.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/write_reconciliation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: A.
- Pure move: constants `_ACCEPTED_REMOTE_SCHEMES` and `_REMOTE_DEFAULT_PORTS` move with `remote_identity`.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/git/remote_write.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/write_reconciliation.py`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan and update `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_service_dispatch.py` (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/git -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A security scan or patch target misses the new module. → **Mitigation**: The approval-independence scan globs the package; patch targets are retargeted and `rg` verifies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | — |  |
| 2 | Phase 2 | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-224257_01_scripts_mcp_servers_git_remote_write.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224257_02_scripts_mcp_servers_git_format_output.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224257_03_scripts_mcp_servers_git_git_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224257_04_scripts_mcp_servers_git_write_reconciliation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224257_05_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224257_06_docs_22_mcp_mcp_04_05_git.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224257_07_docs_22_mcp_mcp_05_01_access-control-and-allowlists.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210915_gitwrite001_move-git-write-execution.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-223853
- **Evidence revision**: 0000000000000000000000000000000000000000
- **Related target files**: `scripts/mcp_servers/git/remote_write.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/write_reconciliation.py`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/git/remote_write.py` | 1 | AC-1 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/format_output.py` | 1 | AC-1 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_service.py` | 1 | AC-1 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/write_reconciliation.py` | 1 | AC-1 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_05_git.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_format_output.py` | 2 | AC-1 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_write_postconditions.py` | 2 | AC-1 | `tests/mcp_servers/git/test_git_write_postconditions.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_security_compliance.py` | 2 | AC-1 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_service_dispatch.py` | 2 | AC-1 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-224257 -->
