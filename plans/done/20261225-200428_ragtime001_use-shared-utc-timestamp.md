## Goal
- Use the shared UTC formatter for the RAG ingestion timestamps.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: EventBus sites and timestamp parsing.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Three RAG ingestion sites repeat the format string owned by `format_iso_utc()`.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Call `now_iso()` and `format_iso_utc()`; output strings stay byte-identical.

## Requirements
- `REQ-001`: The three sites use the shared helpers and produce byte-identical strings.
- `REQ-002`: The compact filename timestamp and its `datetime` import stay as they are.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawl_persister.py` | Modify: use `format_iso_utc()` for the mtime and `now_iso()` for the `fetched_at` default. | Repeats the format string twice. | `REQ-001`, `REQ-002` | `scripts/rag/ingestion/crawl_persister.py` `strftime` (checked in Step 2) | `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify: use `now_iso()` for `fetched_at` and drop the unused `datetime` import. | Repeats the format string. | `REQ-001` | `scripts/rag/ingestion/orchestrator.py` `fetched_at` (checked in Step 2) | AC-1 search | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/json_utils.py` | Owner of the format. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/rag` returns no hit and `tests/rag` passes.
- `AC-2` (`REQ-002`): The `tests/rag/ingestion` filename timestamp test passes unchanged.

## Tests
`uv run pytest tests/rag -q` (`REQ-001`).

## Documentation Impact
N/A: the stored format does not change.

## Assumptions
- `datetime.fromtimestamp(..., tz=UTC)` is already UTC, so `astimezone(UTC)` changes nothing.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Call the existing helpers; no new code.

## Implementation steps
1. **Phase 1: crawl_persister.py**
   - [ ] Update `scripts/rag/ingestion/crawl_persister.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: orchestrator.py**
   - [ ] Update `scripts/rag/ingestion/orchestrator.py` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/rag/ingestion/crawl_persister.py` | Unit | `uv run pytest tests/rag -q` | pass | Passing before the change (CI state of HEAD) |

## Risks
- **Risk**: A test that replaces `crawl_persister.datetime` stops covering `fetched_at`. → **Mitigation**: It asserts only the filename prefix, which still uses the module `datetime`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `crawl_persister.py` | Completed | — | — |  |
| 2 | Update `orchestrator.py` | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-200434_01_scripts_rag_ingestion_crawl_persister.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-200434_02_scripts_rag_ingestion_orchestrator.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170230_ragtime001_use-shared-utc-timestamp.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-200428
- **Evidence revision**: ee4496de7492fb5a1421a8fa665a029ebbd9e8a6
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/orchestrator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/ingestion/crawl_persister.py` | 1 | AC-1 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/rag/ingestion/crawl_persister.py` | 1 | AC-2 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/rag/ingestion/orchestrator.py` | 2 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-200434 -->
