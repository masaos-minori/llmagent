## Goal
- Make `tests/rag/test_pipeline_refiner_fallback_counters.py` mypy-clean with type-only edits so `tests/rag` can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site; delete the file's malformed `type: ignore` comments after fixing the underlying type, keeping a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/rag/test_pipeline_refiner_fallback_counters.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/rag/test_pipeline_refiner_fallback_counters.py`, fix each reported error in place, delete the malformed `type: ignore` comments, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- `tests/rag` reported 309 errors across the 24 Plan test files at cycle time (unchanged from the plan-time measurement; mypy run 2026-12-26).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/rag/test_pipeline_refiner_fallback_counters.py`: no error.
- `uv run pytest tests/rag/test_pipeline_refiner_fallback_counters.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-120953 | 20261226-120953 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-120953 | 20261226-120953 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-120953 | 20261226-120953 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1129.51s (0:18:49) (no new tests in this batch); tests/rag pytest 1235 passed, equal to the HEAD baseline 1235 passed (type-only edits); tests/rag mypy 309 -> 0 errors across the 24 error-reporting test files; primary mypy Success (1202 files, tests/rag now a single gate entry); drift, skill-size, suppression and docs gates Pass; mutation proof: reverting the file to its pre-fix state reports 4 mypy errors in its sub-directory; the applied fix (two captured_reranked lists are annotated with the RawHit-merged-RankedHit union, the refine_context spy assignment goes through setattr and the fallback_reason read casts to str) leaves 0 errors |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3`
- **Source issue**: issues/20261225-203646_tmrag001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-222029_tmrag001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001653
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback_counters.py`
