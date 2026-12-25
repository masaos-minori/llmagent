## Goal
- Make `tests/tools/test_check_needs_confirmation_inventory.py` mypy-clean with type-only edits so `tests/tools` can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site; delete the file's malformed `type: ignore` comments after fixing the underlying type, keeping a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/tools/test_check_needs_confirmation_inventory.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/tools/test_check_needs_confirmation_inventory.py`, fix each reported error in place, delete the malformed `type: ignore` comments, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- `tests/tools` reported 29 errors across the twelve Plan test files at cycle time (20 `arg-type`, 6 `no-any-return`, 1 each `func-returns-value`, `attr-defined`, `union-attr`; mypy run 2026-12-25) and holds no malformed `type: ignore` comments, so suppression cleanup is limited to deleting suppressions mypy flags as unused.

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/tools/test_check_needs_confirmation_inventory.py`: no error.
- `uv run pytest tests/tools/test_check_needs_confirmation_inventory.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-073938 | 20261226-073938 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-073938 | 20261226-073938 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-073938 | 20261226-073938 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 0 failed (no new tests in this batch); tests/tools pytest 4097 passed, 0 failed (same as before, type-only edits); tests/tools mypy 29 -> 0 errors across the 12 files; primary mypy Success (879 files, tests/tools now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; mutation proof: reverting the Any cast on SimpleNamespace raises 3 arg-type errors; reverted, mypy-clean |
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
- **Source issue**: issues/20261225-203645_tmtools001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-212141_tmtools001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-235519
- **Related target files**: `tests/tools/test_check_needs_confirmation_inventory.py`
