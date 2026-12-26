## Goal
- Make `tests/agent/test_llm_turn_runner.py` mypy-clean with type-only edits so the 8 named `tests/agent` top-level files can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site; delete the file's malformed `type: ignore` comments after fixing the underlying type, keeping a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/agent/test_llm_turn_runner.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/agent/test_llm_turn_runner.py`, fix each reported error in place, delete the malformed `type: ignore` comments, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- the 8 named `tests/agent` top-level files reported 27 errors across the five Plan test files at cycle time, including 6 `Invalid "type: ignore" comment` syntax errors (mypy run, 2026-12-25).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/agent/test_llm_turn_runner.py`: no error.
- `uv run pytest tests/agent/test_llm_turn_runner.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-161003 | 20261226-161003 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-161003 | 20261226-161003 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-161003 | 20261226-161003 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1177.12s (0:19:37) (no new tests in this batch); the 8 named tests/agent files pytest 322 passed, equal to the HEAD baseline 322 passed (type-only edits); the 8 named files mypy 200 -> 0 errors; primary mypy Success (1383 files, the 8 files now individual gate entries); drift, skill-size, suppression and docs gates Pass; mutation proof: reverting the file to its pre-fix state reports 123 mypy errors in the 8-file gate slice; the applied fix (the context and guard attribute trees are routed through module-level _ctx and _guard accessor helpers, the tool-call fixture lists are annotated list Any with malformed literals through cast Any, the two streaming error-kind literals go through cast Any, two message locals are annotated LLMMessage, the real-guard helper returns Any for its guard, four recording side_effects become defs so list.append is not used as a value, one content-length read narrows to str, the tracer argument goes through cast Any and a side_effect stub drops its return of a None-returning save) leaves 0 errors |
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
- **Source issue**: issues/20261225-203647_tmagent003_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223918_tmagent003_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-002802
- **Related target files**: `tests/agent/test_llm_turn_runner.py`
