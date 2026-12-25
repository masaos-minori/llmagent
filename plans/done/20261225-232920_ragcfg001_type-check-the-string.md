## Goal
- Reject non-string values for the string keys of RagPipelineConfig.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Other validators.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Six keys are wrapped in `str()`, so a list or number is accepted as text.

## Reason for Change
See the source Issue.

## Implementation Intent
Use `get_typed`.

## Requirements
- `REQ-001`: A non-string value for llm_url, embed_url, rag_db_path, sqlite_vec_so, or either prompt template raises ValueError; absent keys keep defaults and the shipped config loads unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Replace the six str() coercions. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` `from_dict` (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A non-string value for llm_url, embed_url, rag_db_path, sqlite_vec_so, or either prompt template raises ValueError; absent keys keep defaults and the shipped config loads unchanged. `uv run pytest tests/mcp_servers/rag_pipeline -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/rag_pipeline -q`.

## Documentation Impact
N/A: no documented behaviour changes.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- A present None is treated as absent (get_typed), like the other typed keys; TOML cannot express null.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/rag_pipeline -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A deployed config with a non-string value stops the server at start. → **Mitigation**: Intended by the issue; the shipped config holds only strings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-233013 | 20261225-233013 |  |
| 2 | Phase 2 | Completed | 20261225-233013 | 20261225-233013 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-232927_01_scripts_mcp_servers_rag_pipeline_rag_pipeline_models.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210917_ragcfg001_type-check-the-string.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-232920
- **Evidence revision**: 9ca57c18635a177b2f2f8df3d2d500444cdf1f50
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-232927 -->
