## Goal
- Refuse a non-SQLite or malformed dedup store with the typed `DedupStoreError`, so the operator resolution can archive and recreate it.

## Priority
High

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: The resolution sequence, archive naming and marker semantics.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
Observed: for a file of non-SQLite bytes, both `DedupStore(path)` and `resolve_store(path)` raise `sqlite3.DatabaseError: file is not a database`. `resolve_store` catches only `DedupStoreError` from its probe, so the one operation that can replace the store fails on it.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Convert a non-operational database error into the typed refusal at the open boundary.

## Requirements
- `REQ-001`: Opening a corrupt dedup store raises `DedupStoreError` with state `legacy_or_unverified` and closes the connection.
- `REQ-002`: `resolve_store` replaces a corrupt store; `sqlite3.OperationalError` still propagates and archives nothing.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | Modify: wrap the open and classification in `DedupStore.__init__`. | The behaviour or structure is here. | REQ-001, REQ-002 | `DedupStore.__init__` closes and re-raises on `Exception` only in `scripts/shared/mcp_dedup.py` (checked in Step 3) | `tests/shared/test_mcp_dedup_identity.py` | Verified |
| `tests/shared/test_mcp_dedup_identity.py` | Modify: add corrupt-file and locked-store cases. | It pins the change. | REQ-001, REQ-002 | `TestOperatorResolution` in `tests/shared/test_mcp_dedup_identity.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Opening a corrupt dedup store raises `DedupStoreError` with state `legacy_or_unverified` and closes the connection.
- `AC-2` (`REQ-002`): `resolve_store` replaces a corrupt store; `sqlite3.OperationalError` still propagates and archives nothing.

## Tests
Unit tests for the three criteria; ruff, mypy, pytest. (REQ-001, REQ-002)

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
| `scripts/shared/mcp_dedup.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `tests/shared/test_mcp_dedup_identity.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
Put the PRAGMA statements and the classification inside one `try`. Re-raise `sqlite3.OperationalError` first, then convert `sqlite3.DatabaseError`.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/shared/mcp_dedup.py` (REQ-001)
   - [ ] Edit `tests/shared/test_mcp_dedup_identity.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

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
| implementations/20261225-000118_01_scripts_shared_mcp_dedup.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000118_02_tests_shared_test_mcp_dedup_identity.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235801_dedupfix001_corrupt-dedup-store-resolution.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235936
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/mcp_dedup.py` | 1 | AC-1 | `tests/shared/test_mcp_dedup_identity.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/shared/mcp_dedup.py` | 1 | AC-2 | `tests/shared/test_mcp_dedup_identity.py` | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `tests/shared/test_mcp_dedup_identity.py` | 1 | AC-1 | `tests/shared/test_mcp_dedup_identity.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `tests/shared/test_mcp_dedup_identity.py` | 1 | AC-2 | `tests/shared/test_mcp_dedup_identity.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000118 -->
