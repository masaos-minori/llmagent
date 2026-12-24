## Goal
- Log the exception when a health probe fails.

## Priority
Medium

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: Health payload fields and status codes.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_probe_rag_db_state`, `_llm_reachable` and `_embed_reachable` catch `Exception` and return a failed state without logging, so an operator sees an unhealthy state with no cause.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Log each probe failure and keep the returned state.

## Requirements
- `REQ-001`: Each of the three probes logs one warning with the exception.
- `REQ-002`: Returned values and the health payload are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: add a warning in the three probe handlers. | The behaviour or structure is here. | REQ-001, REQ-002 | `_probe_rag_db_state`, `_llm_reachable`, `_embed_reachable` return without logging in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (checked in Step 3) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify: add raising-probe cases. | It pins the change. | REQ-001, REQ-002 | existing health endpoint tests in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each of the three probes logs one warning with the exception.
- `AC-2` (`REQ-002`): Returned values and the health payload are unchanged.

## Tests
Unit test with a raising probe; ruff, mypy, pytest. (REQ-001, REQ-002)

## Documentation Impact
Regenerate references and manifests with `tools/generate_reference_table.py` when a documented symbol changes; otherwise no document change.

## Assumptions
- N/A: none

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | none | none | none | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
Use the module logger with `exc_info=True`.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (REQ-001)
   - [ ] Edit `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

## Risks
- **Risk**: a refactor changes check order or a message → **Mitigation**: existing tests stay unchanged and pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change | In Progress | — | — |  |
| 2 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-000120_01_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000120_02_tests_mcp_servers_rag_pipeline_test_rag_pipeline_server_endpoints.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235804_ragprobe001_silent-health-probe-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235939
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 1 | AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 1 | AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000120 -->
