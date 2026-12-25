## Goal
- One canonical path is stored and looked up, whatever spelling the caller uses.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Chunk id definition, `allowed_dirs` semantics, schema.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
source_path keeps the caller's spelling while read predicates compare resolved paths.

## Reason for Change
See the source Issue.

## Implementation Intent
Resolve at the input boundary only.

## Requirements
- `REQ-001`: Every spelling of one file yields one documents row that search_docs, stats, outline, and grep_docs report.
- `REQ-002`: Refresh deletion detection removes the row of a deleted file for every spelling used to index it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_decision.py` | Modify the file to return and scan resolved paths. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/mcp_servers/mdq/index_decision.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify the file to resolve the `outline` path and explicit `grep_docs` paths after authorization. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/mdq_service.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Create the new file to cover relative, `..`, and symlinked-directory spellings. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/mcp_servers/mdq/` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify the file to state path identity and the operator action for an existing index. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `docs/22_mcp/mcp_04_04_mdq.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/index_write.py` | `source_path`, `doc_id`, and `chunk_id` inputs. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Every spelling of one file yields one documents row that search_docs, stats, outline, and grep_docs report.
- `AC-2` (`REQ-002`): Refresh deletion detection removes the row of a deleted file for every spelling used to index it.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.
- `REQ-002`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Documentation Impact
Path identity and the rebuild step.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_decision.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Create | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- Owner decision (recommended option): no data migration; `mdq.sqlite` is derived, so an index holding non-canonical rows is rebuilt by deleting the file and indexing again.
- The `.md` suffix test stays on the spelled path, so a `.md` symlink keeps being indexable.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/mcp_servers/mdq/index_decision.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [x] Change `scripts/mcp_servers/mdq/mdq_service.py` (REQ-001).
3. **Phase 3**
   - [x] Change `tests/mcp_servers/mdq/test_mdq_path_identity.py` (REQ-001, REQ-002).
4. **Phase 4**
   - [x] Change `docs/22_mcp/mcp_04_04_mdq.md` (REQ-001, REQ-002).
5. **Phase 5**
   - [x] Run the validation plan (`REQ-001`, `REQ-002`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: An existing non-canonical row collides on chunk_id when its file is indexed again. → **Mitigation**: The documented rebuild removes it; the failure was already present before this change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |
| 4 | Phase 4 | Completed |  |  |  |
| 5 | Phase 5 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-010724_mdqpath001_store-and-match-canonical.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-011814
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_path_identity.py`, `docs/22_mcp/mcp_04_04_mdq.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_decision.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/mdq/index_decision.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 2 | AC-1 | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_path_identity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 4 | AC-1, AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 4 | AC-1, AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-011821 -->
