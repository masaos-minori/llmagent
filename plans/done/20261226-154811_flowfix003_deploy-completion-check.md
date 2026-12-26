## Goal
- A deployment places and tracks every binary, fails before changing anything when a binary is stale, and is described by one build and deploy order.

## Priority
High

## Scope
- **In-Scope**: Tracking and placement of `llmctl` and `eventbus`, the strict freshness default, and the deployment documents.
- **Out-of-Scope**: Running a build, deployment, database initialization, service setup, or agent start on the host; shared `patchelf` and ccache handling in the build scripts; database migration; the module layout of the binmod issues. The source Issue stays open for the host run.
- **Dependencies**: N/A: none

## Background
Production runs binaries only. The schema file and the configuration directory defects of the Issue are already fixed on the current branch.

## Problem
`llmctl` and `eventbus` are neither placed, checked, nor recorded, and a stale binary only warns while `DEPLOYED_REV` records the newer commit.

## Reason for Change
The revision record can claim a fix that the running binaries do not hold.

## Implementation Intent
Add the two binaries to the single source table, record their build information, and move the freshness check before the first write.

## Requirements
- `REQ-001`: The freshness check and the revision record cover `llmctl` and `eventbus`, each as its own rebuild unit.
- `REQ-002`: Their build scripts record build information and restore it on rollback.
- `REQ-003`: `deploy/deploy.sh` places all thirteen binaries and, unless `DEPLOY_STRICT_BINARIES=0`, exits non-zero on a stale or unknown binary before it writes anything.
- `REQ-004`: The deploy skill and document give the build order for a first deployment and an update, and no longer say that production runs from `scripts/`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/manage_binaries.py` | Modify `BINARY_SOURCES` and `_MCP_NAMES` to track `llmctl` and `eventbus`. | The two binaries are not tracked. | REQ-001 / AC-1 | `_MCP_NAMES` is every name but `agent` (checked in Step 3) | `tests/tools/test_manage_binaries.py` | Verified |
| `tests/tools/test_manage_binaries.py` | Modify the name tests and add tests for the two binaries, their rollback, and the strict default. | The tests pin eleven names. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `test_binary_sources_cover_entries_and_binary_names` (checked in Step 3) | itself | Verified |
| `deploy/build_llmctl_binary.sh` | Modify the placement and rollback steps to keep build info. | It writes no build info. | REQ-002 / AC-2 | Placement by `mv -f` with no `write-info` (checked in Step 3) | `tests/tools/test_manage_binaries.py` | Verified |
| `deploy/build_eventbus_binary.sh` | Modify the placement and rollback steps to keep build info. | It writes no build info. | REQ-002 / AC-2 | Placement by `mv -f` with no `write-info` (checked in Step 3) | `tests/tools/test_manage_binaries.py` | Verified |
| `deploy/deploy.sh` | Modify placement to cover the two binaries and check freshness strictly before any write. | A stale deployment only warns, after copying. | REQ-003 / AC-3 | `DEPLOY_STRICT_BINARIES:-0` (checked in Step 3) | `tests/tools/test_manage_binaries.py` | Verified |
| `skills/deploy/workflow.md` | Modify the build phase, the first-run order, and the recovery step. | They omit the two builds and name `scripts/` as a runtime source. | REQ-004 / AC-4 | `run from the deployed` in Phase 1b (checked in Step 3) | N/A: documentation or data | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Modify the statements on `scripts/`, the binary set, the failure default, and the build order. | They contradict the binary-only deployment. | REQ-004 / AC-4 | `stays deployed alongside the binaries` (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/build_binaries.sh` | Accepts only its own names in `BUILD_ONLY`. | REQ-004 |
| `tools/list_pending_deploy.py` | Reads the revision record; its fields do not change. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A change under `scripts/eventbus/` marks `eventbus` and `llmctl` stale and no MCP binary, and the record holds both.
- `AC-2` (`REQ-002`): Both scripts call `write-info`, and `--rollback` restores the previous build information.
- `AC-3` (`REQ-003`): In `deploy/deploy.sh` the check precedes the first write, is strict by default, and the list to swap holds the two names.
- `AC-4` (`REQ-004`): The documents name the three build scripts in order and hold no statement that production runs from `scripts/`.

## Tests
Unit tests in the binaries test file for the two names, their staleness, rollback of build information, and the text of the deploy script; `tests/deploy` passes.

## Documentation Impact
The deploy skill and the deployment document (REQ-004).

## Assumptions
- A host whose `llmctl` or `eventbus` has no build information reports `unknown` and fails the next deployment until they are rebuilt; this is intended.
- The frozen Plan binmod001 also targets deployment files for the module layout; it follows this Plan, as its Issue states.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the documented order works on the host. | No build or deployment run. | A run on the user's instruction. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/manage_binaries.py` | Modify | Medium | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_manage_binaries.py` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `deploy/build_llmctl_binary.sh` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `deploy/build_eventbus_binary.sh` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `deploy/deploy.sh` | Modify | Medium | N/A | N/A | not applicable (not rsynced) |
| `skills/deploy/workflow.md` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | N/A | N/A | not applicable (not rsynced) |

## Design
Task path B (seven files, deployment behavior).

`llmctl` sources: the `scripts/` packages its launcher imports, the top-level `mcp_servers` modules, its build script (which holds the launcher), and the dependency files. `eventbus`: `scripts/eventbus/`, `scripts/shared/`, and the dependency files. `_MCP_NAMES` selects by the `mcp_` prefix, so the two stay separate units.

The strict check runs on the build output directory before the first write, so a refused deployment leaves the host unchanged.

## Implementation steps
1. **Phase 1: Tracking**
   - [ ] Add the two binaries (REQ-001; `tools/manage_binaries.py`)
   - [ ] Update and add tests (REQ-001, REQ-002, REQ-003; `tests/tools/test_manage_binaries.py`)
2. **Phase 2: Scripts**
   - [ ] Add build information recording (REQ-002; `deploy/build_llmctl_binary.sh`)
   - [ ] Add build information recording (REQ-002; `deploy/build_eventbus_binary.sh`)
   - [ ] Change placement and check before writing (REQ-003; `deploy/deploy.sh`)
3. **Phase 3: Documents**
   - [ ] State the build order (REQ-004; `skills/deploy/workflow.md`)
   - [ ] Remove the outdated statements (REQ-004; `docs/90_deployment/deployment_01_deployment.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| binaries tool and scripts | Unit | `uv run pytest tests/tools/test_manage_binaries.py tests/tools/test_build_binaries_script.py tests/deploy` | all pass | Not run on host: run at implementation |
| deploy run | Manual | `bash deploy/deploy.sh` | exit 0 | Not run on host: needs the user's instruction; hand off to the owner |

## Risks
- **Risk**: The strict default blocks a deployment that was accepted before → **Mitigation**: the message names the rebuild commands, and `DEPLOY_STRICT_BINARIES=0` restores the warning.
- **Risk**: The path table of `llmctl` misses an imported package → **Mitigation**: the table lists every package the launcher names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Track the two binaries | Completed | — | 20261226-155947 |  |
| 2 | Record build information and check before writing | Completed | — | 20261226-155947 |  |
| 3 | Update the deployment documents | Completed | — | 20261226-155947 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-154828_01_tools_manage_binaries.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-154828_02_tests_tools_test_manage_binaries.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-154828_03_deploy_build_llmctl_binary.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-154828_04_deploy_build_eventbus_binary.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-154828_05_deploy_deploy.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-154828_06_skills_deploy_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-154828_07_docs_90_deployment_deployment_01_deployment.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-113129_flowfix003_deploy-completion-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-154811
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `tools/manage_binaries.py`, `tests/tools/test_manage_binaries.py`, `deploy/build_llmctl_binary.sh`, `deploy/build_eventbus_binary.sh`, `deploy/deploy.sh`, `skills/deploy/workflow.md`, `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: placement, check, and record | `tools/manage_binaries.py` | 1 | AC-1 | Unit tests | Explicit in issue |
| REQ-001 | Required Changes: placement, check, and record | `tests/tools/test_manage_binaries.py` | 1 | AC-1, AC-2, AC-3 | Unit tests | Explicit in issue |
| REQ-002 | Required Changes: freshness check of the two binaries | `tests/tools/test_manage_binaries.py` | 1 | AC-1, AC-2, AC-3 | Unit tests | Derived from confirmed evidence |
| REQ-003 | Required Changes: decide the stale failure default | `tests/tools/test_manage_binaries.py` | 1 | AC-1, AC-2, AC-3 | Unit tests | Explicit in issue |
| REQ-002 | Required Changes: freshness check of the two binaries | `deploy/build_llmctl_binary.sh` | 2 | AC-2 | Unit tests | Derived from confirmed evidence |
| REQ-002 | Required Changes: freshness check of the two binaries | `deploy/build_eventbus_binary.sh` | 2 | AC-2 | Unit tests | Derived from confirmed evidence |
| REQ-003 | Required Changes: decide the stale failure default | `deploy/deploy.sh` | 2 | AC-3 | Unit tests | Explicit in issue |
| REQ-004 | Required Changes: full build order | `skills/deploy/workflow.md` | 3 | AC-4 | Review of the documents | Explicit in issue |
| REQ-004 | Required Changes: full build order | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-4 | Review of the documents | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-154828 -->
