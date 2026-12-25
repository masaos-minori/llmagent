## Goal
- Delete the unread git audit serialization and verify ADR-012 INV-07/INV-10 against the written record.

## Priority
Medium

## Scope
- **In-Scope**: The unread field and method, an unused mixin, their test stubs, new record tests, and one verification-row path.
- **Out-of-Scope**: `_serialize_state()`, the written record, pipeline stage order, ADR decisions and invariants.
- **Dependencies**: The frozen, unimplemented `mcpsrv002` plan changes `git_server.py`, which this Plan does not edit.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/mcp_servers/`.

## Problem
`PipelineResult.audit_record` has no reader, and the three INV-07/INV-10 tests only assert that `audit()` returns a dict.

## Reason for Change
The documented verification covers a value nobody writes.

## Implementation Intent
Write the record tests first, then delete the unused serialization.

## Requirements
- `REQ-001`: INV-07 and INV-10 are verified by tests that read the appended record and fail when it lacks identity, pre-condition, or post-condition.
- `REQ-002`: The unread field, method, mixin, and stubs are removed; the written record, rejection responses, and stage order are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Modify: add `TestAuditLogVerification` asserting the appended record. | The named verification must cover the written record. | `REQ-001` | AC-1 (checked in Step 2) | `_serialize_state` and `details["pre_condition"]` in `scripts/mcp_servers/git/git_server.py` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify: remove `PipelineResult.audit_record` and its two assignments. | Unread field. | `REQ-002` | AC-2 (checked in Step 2) | `audit_record=state.audit()` | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Modify: remove `RepositoryState.audit` and the unreachable statement after it. | Unread serialization. | `REQ-002` | AC-2 (checked in Step 2) | `def audit(self)` | Verified |
| `scripts/mcp_servers/git/git_models.py` | Modify: remove `RepositoryStateMixin` and the unused `RepositoryState` import. | No subclass or reference. | `REQ-002` | AC-2 (checked in Step 2) | `class RepositoryStateMixin` | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify: remove the old `TestAuditLogVerification`, the `audit()` delegation test, and the stubs. | They call the removed method. | `REQ-002` | AC-2 (checked in Step 2) | `state.audit()` | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify: drop the `audit.return_value` stubs. | Stubs for a removed method. | `REQ-002` | AC-2 (checked in Step 2) | `snap.audit.return_value` | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify: drop the `audit.return_value` stubs. | Stubs for a removed method. | `REQ-002` | AC-2 (checked in Step 2) | `snap.audit.return_value` | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify: drop the `audit.return_value` stubs. | Stubs for a removed method. | `REQ-002` | AC-2 (checked in Step 2) | `snap.audit.return_value` | Verified |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify the INV-07, INV-10 verification row to the new test path. | The row names tests that are replaced. | `REQ-001` | AC-1 (checked in Step 2) | row `audit records include the correct repository identity` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | The written record | `REQ-001` |
| `tests/conftest.py` | Audit fixture | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The new tests fail under each of the three mutations of `call_tool`, and the ADR row names them.
- `AC-2` (`REQ-002`): `rg -n "audit_record=|def audit\(self\)|RepositoryStateMixin" scripts/mcp_servers/git` finds nothing and `uv run pytest tests/mcp_servers/git` passes.

## Tests
Real-repository record tests through `/v1/call_tool`; existing git suite. (`REQ-001`, `REQ-002`)

## Documentation Impact
ADR-012 Verification table, test names only (Document References by Task: MCP).

## Assumptions
- Updating a verification-row test path is a factual edit; no decision or invariant text changes, so no decision approval entry is added (recommended option for the Issue's open question).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/repository_state.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_models.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_repository_state.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B: audit behaviour. Deletion of an unread value; the written record is produced by `_serialize_state()` alone.

## Implementation steps
1. **Phase 1: Replace the verification and delete the unread record**
   - [ ] Implement the changes of the target rows (`REQ-001`, `REQ-002`; `tests/mcp_servers/git/test_git_live_enforcement.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/git_models.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`)
   - [ ] Run `uv run pytest tests/mcp_servers` (`REQ-001`, `REQ-002`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Unit | `uv run pytest tests/mcp_servers` | All pass | Pass (`tests/mcp_servers/git`); `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: The written record changes unnoticed. → **Mitigation**: `git_server.py` is not edited and the new tests pin the exact pre/post values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the verification and delete the unread record | Completed | — | 20261225-184138 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-184051_01_tests_mcp_servers_git_test_git_live_enforcement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_02_scripts_mcp_servers_git_write_protection_pipeline.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_03_scripts_mcp_servers_git_repository_state.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_04_scripts_mcp_servers_git_git_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_05_tests_mcp_servers_git_test_repository_state.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_06_tests_mcp_servers_git_test_mcp_git.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_07_tests_mcp_servers_git_test_git_service_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_08_tests_mcp_servers_git_test_git_security_compliance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-184051_09_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165154_gitstate001_unify-git-state-serialization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-184044
- **Evidence revision**: fc5f0ad601f4f2dab1bd870d317038eb2732f088
- **Related target files**: `tests/mcp_servers/git/test_git_live_enforcement.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/git_models.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_live_enforcement.py` | 1 | AC-1 | `_serialize_state` and `details["pre_condition"]` in `scripts/mcp_servers/git/git_server.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/mcp_servers/git/write_protection_pipeline.py` | 1 | AC-2 | `audit_record=state.audit()` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/mcp_servers/git/repository_state.py` | 1 | AC-2 | `def audit(self)` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/mcp_servers/git/git_models.py` | 1 | AC-2 | `class RepositoryStateMixin` | Explicit in issue |
| REQ-002 | Required Changes | `tests/mcp_servers/git/test_repository_state.py` | 1 | AC-2 | `state.audit()` | Explicit in issue |
| REQ-002 | Required Changes | `tests/mcp_servers/git/test_mcp_git.py` | 1 | AC-2 | `snap.audit.return_value` | Explicit in issue |
| REQ-002 | Required Changes | `tests/mcp_servers/git/test_git_service_dispatch.py` | 1 | AC-2 | `snap.audit.return_value` | Explicit in issue |
| REQ-002 | Required Changes | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-2 | `snap.audit.return_value` | Explicit in issue |
| REQ-001 | Required Changes | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 1 | AC-1 | row `audit records include the correct repository identity` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-184051 -->
