## Goal
- Remove RAG pipeline state that only tests use.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Stage order, stage statuses and the MCP service.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The `db_config` route and three `last_*` attributes have no production caller.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Make the four connection values the only inputs and the run result the only output.

## Requirements
- `REQ-001`: The `db_config` route and the three attributes no longer exist.
- `REQ-002`: Errors, `PipelineRunResult` content and log output are unchanged; `last_timings` stays.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/db_connection.py` | Modify: remove `db_config`, its branch and import. | Unused configuration route. | `REQ-001`, `REQ-002` | `RagDatabaseConnection.__init__` (checked in Step 2) | `tests/rag/test_db_connection.py` | Verified |
| `scripts/rag/stage_lifecycle.py` | Modify: remove the three attributes and the `SearchDiagnostics` import. | Unread state. | `REQ-001`, `REQ-002` | `RagPipelineStageLifecycle.__init__` (checked in Step 2) | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py` | Verified |
| `tests/rag/test_db_connection.py` | Modify: delete the typed-configuration pass-through test. | Exercises the removed route. | `REQ-001` | `test_typed_config_is_passed_through_when_no_path_given` (checked in Step 2) | itself | Verified |
| `tests/rag/test_stage_lifecycle.py` | Modify: assert on the run result. | Reads removed attributes. | `REQ-001`, `REQ-002` | `lifecycle.last_fetch_result` (checked in Step 2) | itself | Verified |
| `tests/rag/test_stage_observability.py` | Modify: fix the module docstring. | Names a removed attribute. | `REQ-001` | module docstring (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | Modify: name the run result's stage results. | Names a removed attribute. | `REQ-001` | refiner sentence (checked in Step 2) | documentation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/pipeline.py` | Only production constructor. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n db_config scripts/rag/db_connection.py` and `rg -n 'last_stage_results|last_fetch_result|last_search_diagnostics' scripts/rag` return nothing.
- `AC-2` (`REQ-002`): `tests/rag` and `tests/mcp_servers/rag_pipeline` pass.

## Tests
`uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` (`REQ-001`).

## Documentation Impact
One sentence in the RAG diagnostics document.

## Assumptions
- No out-of-tree reader exists.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/db_connection.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/stage_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/test_db_connection.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/test_stage_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/test_stage_observability.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Make the four connection values the only inputs and the run result the only output.

## Implementation steps
1. **Phase 1: db_connection.py**
   - [ ] Update `scripts/rag/db_connection.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: stage_lifecycle.py**
   - [ ] Update `scripts/rag/stage_lifecycle.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: test_db_connection.py**
   - [ ] Update `tests/rag/test_db_connection.py` as its target row states (`REQ-001`)
4. **Phase 4: test_stage_lifecycle.py**
   - [ ] Update `tests/rag/test_stage_lifecycle.py` as its target row states (`REQ-001`, `REQ-002`)
5. **Phase 5: test_stage_observability.py**
   - [ ] Update `tests/rag/test_stage_observability.py` as its target row states (`REQ-001`)
6. **Phase 6: agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md**
   - [ ] Update `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/rag/db_connection.py` | Unit | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A removed assertion loses coverage. → **Mitigation**: Each one is re-expressed on `PipelineRunResult`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `db_connection.py` | Completed | — | 20261225-195125 |  |
| 2 | Update `stage_lifecycle.py` | Completed | — | 20261225-195125 |  |
| 3 | Update `test_db_connection.py` | Completed | — | 20261225-195125 |  |
| 4 | Update `test_stage_lifecycle.py` | Completed | — | 20261225-195125 |  |
| 5 | Update `test_stage_observability.py` | Completed | — | 20261225-195125 |  |
| 6 | Update `agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | Completed | — | 20261225-195125 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-195033_01_scripts_rag_db_connection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-195033_02_scripts_rag_stage_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-195033_06_docs_23_agent_agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170229_ragsurface001_remove-test-only-pipeline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-195026
- **Evidence revision**: 1ad9fe36f43b2846478dfe1e692dc0d2c6476575
- **Related target files**: `scripts/rag/db_connection.py`, `scripts/rag/stage_lifecycle.py`, `tests/rag/test_db_connection.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`, `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/db_connection.py` | 1 | AC-1 | `tests/rag/test_db_connection.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/rag/db_connection.py` | 1 | AC-2 | `tests/rag/test_db_connection.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/stage_lifecycle.py` | 2 | AC-1 | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/rag/stage_lifecycle.py` | 2 | AC-2 | `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/rag/test_db_connection.py` | 3 | AC-1 | `tests/rag/test_db_connection.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/rag/test_stage_lifecycle.py` | 4 | AC-1 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/rag/test_stage_lifecycle.py` | 4 | AC-2 | `tests/rag/test_stage_lifecycle.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/rag/test_stage_observability.py` | 5 | AC-1 | `tests/rag/test_stage_observability.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | 6 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-195033 -->
