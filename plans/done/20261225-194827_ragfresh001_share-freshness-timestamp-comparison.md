## Goal
- Share one freshness timestamp comparison.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Freshness rules and the stored timestamp format.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Parsing, UTC defaulting, errors and the strict comparison are written twice.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Add `parse_fetched_at()` and `is_older_than_stored()` to `etag_manager.py`; both guards call them and keep their own guard order.

## Requirements
- `REQ-001`: Timestamp parsing and comparison exist once.
- `REQ-002`: Exception types, messages, `__cause__`, guard order and the number of reads are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Modify: add the two functions and use them; remove the private copies. | Owns the error types. | `REQ-001`, `REQ-002` | `_parse_incoming`, `_is_stale_update` (checked in Step 2) | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/document_manager.py` | Modify: use the two functions in `_stale_candidate()`. | Duplicate of the guard. | `REQ-001`, `REQ-002` | `_stale_candidate` (checked in Step 2) | `tests/rag/ingestion/test_ingester_etag_guard.py` | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify: update the docstring naming `_is_stale_update`. | Names a removed method. | `REQ-001` | verdict-false test docstring (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify: name the shared functions as raise sites. | Names removed methods. | `REQ-001` | section 4.9.1 (checked in Step 2) | documentation gates | Verified |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify: name the shared functions in the invalid `fetched_at` row. | Names removed methods. | `REQ-001` | invalid `fetched_at` row (checked in Step 2) | documentation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | Caller of `is_stale_incoming()`. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n fromisoformat scripts/rag/ingestion` shows one line.
- `AC-2` (`REQ-002`): `tests/rag` passes without weakened assertions.

## Tests
`uv run pytest tests/rag -q` (`REQ-001`).

## Documentation Impact
Raise-site names in two RAG documents.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/ingestion/document_manager.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Add `parse_fetched_at()` and `is_older_than_stored()` to `etag_manager.py`; both guards call them and keep their own guard order.

## Implementation steps
1. **Phase 1: etag_manager.py**
   - [ ] Update `scripts/rag/ingestion/etag_manager.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: document_manager.py**
   - [ ] Update `scripts/rag/ingestion/document_manager.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: test_ingestion_freshness.py**
   - [ ] Update `tests/rag/ingestion/test_ingestion_freshness.py` as its target row states (`REQ-001`)
4. **Phase 4: rag_02_06_ingestion_pipeline-supporting-components.md**
   - [ ] Update `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` as its target row states (`REQ-001`)
5. **Phase 5: rag_05_04-error-handling-reference.md**
   - [ ] Update `docs/21_rag/rag_05_04-error-handling-reference.md` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Unit | `uv run pytest tests/rag -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: The two error classes get swapped. → **Mitigation**: Existing tests assert class and message for both sides on both callers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `etag_manager.py` | Completed | — | 20261225-194943 |  |
| 2 | Update `document_manager.py` | Completed | — | 20261225-194943 |  |
| 3 | Update `test_ingestion_freshness.py` | Completed | — | 20261225-194943 |  |
| 4 | Update `rag_02_06_ingestion_pipeline-supporting-components.md` | Completed | — | 20261225-194943 |  |
| 5 | Update `rag_05_04-error-handling-reference.md` | Completed | — | 20261225-194943 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-194834_01_scripts_rag_ingestion_etag_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-194834_02_scripts_rag_ingestion_document_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-194834_04_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-194834_05_docs_21_rag_rag_05_04-error-handling-reference.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170229_ragfresh001_share-freshness-timestamp-comparison.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-194827
- **Evidence revision**: 8941c155da5fc804b0c602ca5b7bbaa694c89bc1
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/document_manager.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-1 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/rag/ingestion/etag_manager.py` | 1 | AC-2 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/ingestion/document_manager.py` | 2 | AC-1 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/rag/ingestion/document_manager.py` | 2 | AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/rag/ingestion/test_ingestion_freshness.py` | 3 | AC-1 | `tests/rag/ingestion/test_ingestion_freshness.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 4 | AC-1 | `AC-1` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/21_rag/rag_05_04-error-handling-reference.md` | 5 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-194834 -->
