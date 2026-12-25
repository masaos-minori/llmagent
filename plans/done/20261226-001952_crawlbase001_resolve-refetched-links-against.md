## Goal
- Links of a re-fetched unchanged page resolve against its final URL.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Redirect policy, conditional-header lookup, persistence.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_discover_links_of_unchanged_page` passes the requested URL as the link base.

## Reason for Change
See the source Issue.

## Implementation Intent
Use `result.final_url` and mark it visited, as `_persist_page` does.

## Requirements
- `REQ-001`: A not-modified page behind a redirect queues the same child URLs as a changed page.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify `_discover_links_of_unchanged_page`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/rag/ingestion/orchestrator.py` (checked in Step 2) | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify the tests. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/rag/ingestion/test_crawler_integration.py` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` | The base of urljoin. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A not-modified page behind a redirect queues the same child URLs as a changed page.

## Tests
- `REQ-001`: `uv run pytest tests/rag/ingestion -q`.

## Documentation Impact
N/A: documented behavior is restored.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: A.
- Two statements in the orchestrator; origin, robots and depth rules unchanged.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/rag/ingestion/orchestrator.py` (REQ-001).
2. **Phase 2**
   - [ ] Change `tests/rag/ingestion/test_crawler_integration.py` (REQ-001).
3. **Phase 3**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/rag/ingestion -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A redirect target already queued is skipped. → **Mitigation**: That is the intent of the visited set, as on the changed path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-002014 | 20261226-002014 |  |
| 2 | Phase 2 | Completed | 20261226-002014 | 20261226-002014 |  |
| 3 | Phase 3 | Completed | 20261226-002014 | 20261226-002014 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001958_01_scripts_rag_ingestion_orchestrator.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-000109_crawlbase001_resolve-refetched-links-against.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-001952
- **Evidence revision**: d8745773b7c6c50e35b222d1b388b385d8497693
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_crawler_integration.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/ingestion/orchestrator.py` | 1 | AC-1 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/rag/ingestion/test_crawler_integration.py` | 2 | AC-1 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001958 -->
