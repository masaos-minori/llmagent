## Goal
- Delete the never-instantiated `GitSecurityGuards` and state where the protected-branch rule really runs.

## Priority
Medium

## Scope
- **In-Scope**: The class, the posture message and docstrings, its tests, one document sentence, and a running-path enforcement test.
- **Out-of-Scope**: The write-protection pipeline, `git_ref_validation`, and the posture contract.
- **Dependencies**: Precedes the `seccheck001` change to the same module.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/mcp_servers/`.

## Problem
`GitSecurityGuards` is instantiated only by its own tests, yet the posture message and `mcp_05_03` describe it as the installed guard. Enforcement is `require_branch_refs()` (checkout, pull, push) and `RepositoryState.verify_authorization()` at Stage 3 (all write tools; the only layer for add and commit).

## Reason for Change
A security document that names a guard that does not run misleads a reviewer.

## Implementation Intent
Prove enforcement on the running path with a test, then delete the class and reword.

## Requirements
- `REQ-001`: No `GitSecurityGuards` remains in code, tests, or the MCP documents.
- `REQ-002`: The four posture check ids, order, statuses, and reason codes are unchanged, and no runtime authorization check changes.
- `REQ-003`: Protected-branch denial through `/v1/call_tool` with a `build_service()` service, a real repository, and no mocked snapshot or pipeline has a test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_security.py` | Modify the module: delete `GitSecurityGuards` and the unused import; reword the message and docstrings. | Describes a guard that does not run. | `REQ-001` | AC-1 (checked in Step 2) | `class GitSecurityGuards`; no instantiation under `scripts/` | Verified |
| `scripts/mcp_servers/git/git_service.py` | Modify the module docstring line that calls the class a mixin. | Names the removed class. | `REQ-001` | AC-1 (checked in Step 2) | docstring line `git_security.py — GitSecurityGuards mixin` | Verified |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify: remove `TestGuardsValidateSecurity` and its imports. | Tests only the removed class. | `REQ-002` | AC-2 (checked in Step 2) | `class TestGuardsValidateSecurity` | Verified |
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Create a running-path protected-branch enforcement test. | Existing live tests mock the snapshot and pipeline. | `REQ-003` | AC-3 (checked in Step 2) | `mock_repo_state_snapshot` in `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify the git-mcp posture sentence. | It states a `dependency_unreachable` path that cannot happen. | `REQ-001` | AC-1 (checked in Step 2) | sentence naming `GitSecurityGuards.validate_security` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/repository_state.py` | Stage 3 check | `REQ-001` |
| `scripts/mcp_servers/git/git_ref_validation.py` | Pre-check | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n GitSecurityGuards scripts tests docs/22_mcp` finds nothing.
- `AC-2` (`REQ-002`): The posture tests pass with unchanged id, status, and reason-code assertions.
- `AC-3` (`REQ-003`): The new tests pass, and they fail when the Stage 3 match and the pre-check are disabled.

## Tests
Running-path denial tests for all five write tools; existing posture tests. (`REQ-001`, `REQ-002`, `REQ-003`)

## Documentation Impact
`mcp_05_03` posture paragraph (Document References by Task: MCP).

## Assumptions
- `server.protected_branch_config` stays a fixed `ok` entry: the posture contract requires the id, and configuration emptiness is already rejected by `GitConfig.load()` (recommended option taken).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_security.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Create | Low | N/A | N/A | not applicable (rsynced) |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B: security-describing change. Removal only; `_check_write` and `_check_repo_path` duplicate `GitService._validate_repo` and `is_within_allowed_paths`, which stay.

## Implementation steps
1. **Phase 1: Remove the unused guard class**
   - [ ] Implement the changes of the target rows (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_git_live_enforcement.py`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`)
   - [ ] Run `uv run pytest tests/mcp_servers` (`REQ-001`, `REQ-002`, `REQ-003`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-001`, `REQ-002`, `REQ-003`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/git/git_security.py` | Unit | `uv run pytest tests/mcp_servers` | All pass | Pass (588 tests in `tests/mcp_servers/git`); `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: Deleting the class removes a control. → **Mitigation**: the running-path test is written first and verified by disabling each real check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the unused guard class | Completed | — | 20261225-182308 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-181931_01_scripts_mcp_servers_git_git_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-181931_02_scripts_mcp_servers_git_git_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-181931_03_tests_mcp_servers_git_test_git_security_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-181931_04_tests_mcp_servers_git_test_git_live_enforcement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-181931_05_docs_22_mcp_mcp_05_03_fail-open-fail-closed-and-risk-tiers.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165153_gitguard001_remove-unused-git-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-181924
- **Evidence revision**: a2d0e6725d7db28b11d8f6d9a61cd501539aa2a4
- **Related target files**: `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_git_live_enforcement.py`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_security.py` | 1 | AC-1 | `class GitSecurityGuards`; no instantiation under `scripts/` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_service.py` | 1 | AC-1 | docstring line `git_security.py — GitSecurityGuards mixin` | Explicit in issue |
| REQ-002 | Required Changes | `tests/mcp_servers/git/test_git_security_validation.py` | 1 | AC-2 | `class TestGuardsValidateSecurity` | Explicit in issue |
| REQ-003 | Required Changes | `tests/mcp_servers/git/test_git_live_enforcement.py` | 1 | AC-3 | `mock_repo_state_snapshot` in `tests/mcp_servers/git/test_git_security_compliance.py` | Explicit in issue |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | 1 | AC-1 | sentence naming `GitSecurityGuards.validate_security` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-181931 -->
