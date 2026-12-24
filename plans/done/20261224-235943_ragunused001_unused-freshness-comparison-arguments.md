## Goal
- Remove the two ignored `last_modified` arguments of `DocumentManager._is_file_unchanged`.

## Priority
Low

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: The freshness decision.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_is_file_unchanged` compares only the ETag, but takes `existing_last_modified` and `new_last_modified` (`ruff check --select ARG004`), which suggests a date check that does not happen.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Narrow the private helper to the values it reads.

## Requirements
- `REQ-001`: `_is_file_unchanged` takes only the two ETag values.
- `REQ-002`: Freshness results are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | Modify: narrow `_is_file_unchanged` and its call. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff ARG004 on both `last_modified` arguments in `scripts/rag/ingestion/document_manager.py` (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify: update the helper calls. | It pins the change. | REQ-001, REQ-002 | `_is_file_unchanged()` section in `tests/rag/ingestion/test_ingestion_freshness.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `_is_file_unchanged` takes only the two ETag values.
- `AC-2` (`REQ-002`): Freshness results are unchanged.

## Tests
Existing ingestion tests; ruff, mypy, pytest. (REQ-001, REQ-002)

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
| `scripts/rag/ingestion/document_manager.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
Signature change of a private static method with one caller.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/rag/ingestion/document_manager.py` (REQ-001)
   - [ ] Edit `tests/rag/ingestion/test_ingestion_freshness.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/rag/ingestion/document_manager.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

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
| implementations/20261225-000125_01_scripts_rag_ingestion_document_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000125_02_tests_rag_ingestion_test_ingestion_freshness.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235808_ragunused001_unused-freshness-comparison-arguments.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235943
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/rag/ingestion/document_manager.py`, `tests/rag/ingestion/test_ingestion_freshness.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/rag/ingestion/document_manager.py` | 1 | AC-1 | `tests/rag/ingestion/test_ingestion_freshness.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/rag/ingestion/document_manager.py` | 1 | AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `tests/rag/ingestion/test_ingestion_freshness.py` | 1 | AC-1 | `tests/rag/ingestion/test_ingestion_freshness.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `tests/rag/ingestion/test_ingestion_freshness.py` | 1 | AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000125 -->
