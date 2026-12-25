## Goal
- Make `tests/integration/test_rag_llm_integration.py` mypy-clean with type-only edits so tests/integration can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site. Delete the `type: ignore` suppression mypy reports as unused after fixing its underlying type (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/integration/test_rag_llm_integration.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/integration/test_rag_llm_integration.py`, delete the suppression mypy reports as unused, then fix each remaining error, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- - `tests/integration` reported 48 errors across the twelve Plan test files at cycle time (49 at plan time; mypy run 2026-12-25).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/integration/test_rag_llm_integration.py`: no error.
- `uv run pytest tests/integration/test_rag_llm_integration.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no unused or malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` (source Plan)
- **Source issue**: issues/20261225-203646_tmintg001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-213216_tmintg001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-235901
- **Related target files**: `tests/integration/test_rag_llm_integration.py`
