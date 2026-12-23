## Goal
- Unused workflow re-exports and the forwarding method are removed, and two stale records are corrected.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: ADR-019 is also edited by plans agentboot004, repl004, and agentcmd003; the manifest and generated reference by agentboot001-003, mcpcall002, mcpcall006, and agentcmd005. Implement after them and regenerate. Implement after workflow001 and workflow002.

## Background
- No module imports `ArtifactRef`, `AttemptRecord`, `RetryPolicy`, or `StageDefinition` from the package.
- `StateStore._scalar_count` only forwards to `task_ops`.
- A comment in `models.py` says `reconciliation_required` has no writer, but `retire_replay_directives` writes it.

## Problem
Unused surface and a stale comment.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Drop four re-exports, move the execute-attempt count query into `task_ops`, and correct the state comment and ADR-019 launch paths.

## Requirements
- `REQ-001`: The package exports none of `ArtifactRef`, `AttemptRecord`, `RetryPolicy`, `StageDefinition`.
- `REQ-002`: `StateStore._scalar_count` is gone and `get_execute_attempt_count` delegates to `task_ops`.
- `REQ-003`: The `reconciliation_required` comment and the ADR-019 validate entry match the code.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/__init__.py` | Modify: remove the four re-exports from imports, `__all__`, and the docstring. | No importer uses them. | REQ-001; AC-1 | rg 'from agent.workflow import' scripts tests (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/workflow/task_ops.py` | Modify: add `get_execute_attempt_count(db, session_id)` next to the other count functions. | Keeps count queries in one module. | REQ-002; AC-2 | get_task_count, get_workflow_count (checked in Step 2) | `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/workflow/state_store.py` | Modify: delete `_scalar_count` and delegate `get_execute_attempt_count` to `task_ops` under the lock. | Forwarding-only method. | REQ-002; AC-2 | StateStore._scalar_count (checked in Step 2) | `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/workflow/models.py` | Modify: replace the vocabulary-only comment for `reconciliation_required` with its writer. | The comment is false. | REQ-003; AC-3 | retire_replay_directives UPDATE (checked in Step 2) | N/A: no test covers it | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate to include the new public function. | New symbol. | REQ-002; AC-2 | task_ops entries (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify: regenerate the reference table. | New symbol. | REQ-002; AC-2 | task_ops rows (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add a dated note that `deploy/start_agent.sh` and `deploy/setup_services.sh` also launch `agent.workflow.validate`. | The record names only `deploy.sh`. | REQ-003; AC-3 | rg 'agent.workflow.validate' deploy (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/start_agent.sh` | Launch path | REQ-003 |
| `deploy/setup_services.sh` | Launch path | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `import agent.workflow` succeeds and every existing importer works.
- `AC-2` (`REQ-002`): The attempt-count tests pass with unchanged results.
- `AC-3` (`REQ-003`): The comment names `retire_replay_directives` and ADR-019 names all three deploy scripts.

## Tests
- `tests/agent/workflow/test_workflow_state_store.py`
- `tests/agent/test_orchestrator.py`

## Documentation Impact
ADR-019 note and generated subpackage reference.

## Assumptions
- No out-of-repository code imports the four names.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/__init__.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/task_ops.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/state_store.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/models.py` | Modify | Low | N/A | N/A | rsynced |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Classes stay in `models.py`; only the package surface shrinks. `workflow/validate.py` is not touched.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002, REQ-003; `scripts/agent/workflow/__init__.py`, `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/models.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)
2. **Phase 2: Documentation**
   - [ ] Apply the documentation rows. (REQ-003; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/test_orchestrator.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |
| docs, tools, manifests | Gate | `uv run python tools/run_validation_gates.py` | All selected gates pass | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: ADR-019 edits collide with other plans → **Mitigation**: Append the note after their entries

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015526 |  |
| 2 | Documentation | Completed | — | 20261224-015526 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004041_01_scripts_agent_workflow___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004041_02_scripts_agent_workflow_task_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004041_03_scripts_agent_workflow_state_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004041_04_scripts_agent_workflow_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004041_05_registry_manifests_agent_api.yaml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004041_06_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004041_07_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235212_workflow003_remove-unused-workflow-exports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002417
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/workflow/__init__.py`, `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/models.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/workflow/__init__.py` | 1 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow/task_ops.py` | 1 | AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow/state_store.py` | 1 | AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/workflow/models.py` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `registry/manifests/agent_api.yaml` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004041 -->
