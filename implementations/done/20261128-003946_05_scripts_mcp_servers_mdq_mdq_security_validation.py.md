# Implementation Procedure — scripts/mcp_servers/mdq/mdq_security_validation.py

## Goal

Make an empty FTS index over existing documents a not-ready posture finding instead of a warning
(REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-005 (an unexpectedly empty FTS index is not ready). Acceptance criterion: AC-4.

## Assumptions
- Full form: this row changes the posture gate that blocks the HTTP bind, so the gate's outcome
  changes for a store that currently passes with a warning.
- Only `FAILED` blocks Ready (`scripts/shared/security/result_dto.py` line 98), so the status change
  is what makes the condition not ready; no new status or reason code is added.
- `REASON_DEPENDENCY_UNREACHABLE` is already in the closed vocabulary, so the reason code stays.
- The assertion that pins the current warning lives in `tests/mcp_servers/mdq/test_mdq_security_validation.py`
  (Plan row 20), which is a Plan row with its own document, so it is not a companion here.

## Design decisions
- The empty-index case is treated as a failed check, not as a policy violation with a warning,
  because the Plan states the condition is not ready.
- `NOT_APPLICABLE` is kept when index stats were not collected, so a store with no rows is not
  reported as failed.

## Alternatives considered
- Keep the warning and gate `ready` separately: rejected, because `ready` is derived from the
  dependency map and the posture validation alone (`scripts/mcp_servers/health_response.py` line 65),
  so a warning cannot make the service not ready.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_security_validation.py`

### Procedure
- In `_index_check` (lines 220-244), return `SecurityCheckStatus.FAILED` for the case where the FTS
  row count is zero while documents or chunks exist (the branch at lines 232-238, status line 235),
  keeping the same check id and reason code.
- Leave the `NOT_APPLICABLE` branch (lines 222-228) and the healthy branch (lines 239-244) unchanged.

### Method
- The message text is kept so operators still see which condition failed; the status is the only
  change.

### Details
- The posture gate in `scripts/mcp_servers/mdq/mdq_server.py` reads only `_security_posture.validated`,
  so the bind gate now refuses a bind for an empty index over rows.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_health_posture.py`
  - Procedure, corrected against HEAD: the case the document calls the validated-posture assertion is
    `test_validated_posture_does_not_block_bind` at line 38, and the assertion
    `assert posture.validated is False` is at line 56, not 46. The case stays unchanged; the warning
    assertion itself is not in this file.
  - Add the not-validated bind case for an empty FTS index over rows, so the gate refusal is pinned by
    the new status rather than by the warning the file could not express. The startup the new case builds
    passes every other check, so the refusal can only come from the index check.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py` — the bind gate
    refuses the posture for an empty index over rows.

## Compatibility considerations
- `tests/conftest.py` sets a non-empty auth token and the shipped posture carries every check as OK,
  so the module-import posture stays validated for the existing tests.
- The health body shape is unchanged; only the posture status for one condition changes.
- Two assertions in `tests/mcp_servers/mdq/test_mdq_security_validation.py` (Plan row 20) are red after
  this change and are recorded as the expected intermediate state, not fixed here: the warning pin at
  line 298, and `test_empty_index_warning_keeps_the_posture_validated` at line 366, which asserts the
  posture is validated and ready for the same stats and therefore contradicts AC-4. Row 20's document
  covers only the status assertion and states that nothing else changes, so its procedure must be
  extended to rename and flip the posture case as well when that member is processed.
- Row 20's claim that the fixture is unchanged also does not hold after row 4: its `_create_db` fixture
  at line 62 builds a plain-table `chunks_fts` with no-op trigger bodies, which the definition
  comparison now refuses, so its ready-path tests fail until the fixture moves onto the canonical
  statements.

## Security considerations
- N/A: no path, permission, or secret handling changes; the change makes a data-consistency finding
  gate the bind.

## Rollback considerations
- Reverting restores the warning status; a service that was refused a bind becomes bindable again, so
  rollback is a code revert only.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py tests/mcp_servers/mdq/test_mdq_security_validation.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- An empty FTS index with rows present is not ready and the bind gate refuses it (AC-4); a store with
  no rows is still not applicable.

## Out of Scope
- The readiness vocabulary mapping (row 4); the definition comparison (row 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-133912 | 20261129-133912 | Phase 2 Phase 2 implemented as written: the empty-index-over-rows branch (HEAD lines 232-238, status line 235) now returns SecurityCheckStatus.FAILED with the same check id, reason code, and message. The NOT_APPLICABLE branch (222-228) and the healthy branch (239-244) are unchanged. Citations corrected against HEAD before the change: the function spans 220-244 (the document said 220-245), the healthy branch is 239-244 (the document said 240-245), result_dto.py line 98 was already correct, health_response.py line 71 corrected to 65, and the companion citation corrected to the test method at 38 with the assertion at 56. The drift tool's mechanical suggestions for this document (105, 77, 227-233, 259-264, 58) were rejected as content-based verification disagrees. Post-implementation positions: the branch is 233-239 with the status line at 236, because the reason comment was added at 233. Test-file citations in this document (298, 366, 62) are correct against `tests/mcp_servers/mdq/test_mdq_security_validation.py`; verify_procedure_citations resolves bare numbers against the claim's target file, so they appear as mismatches. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-133912 | 20261129-133912 | Companion `tests/mcp_servers/mdq/test_mdq_health_posture.py` Test Classification: the companion case is new behavior (AC-4 bind gate refuses), the existing validated-posture case is the characterization pin that stays. Companion gained `_validated_startup` and `test_empty_index_over_rows_is_not_validated_and_refuses_bind`, which asserts the posture is not validated, the index check is FAILED with REASON_DEPENDENCY_UNREACHABLE, the gate raises SystemExit(1), and the refusal log carries server.index_available:dependency_unreachable. The startup the case builds passes every other check, so the refusal isolates the index check. 3 tests pass in the companion. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-133912 | 20261129-133912 | Targeted run: test_mdq_health_posture.py 3 passed; test_mdq_security_validation.py 4 failed, 32 passed. The failures are the expected intermediate state recorded in Compatibility: the warning pin at 298 and the posture pin at 366 are row 20's work, and the two ready-path failures are row 20's plain-table fixture refused by row 4's definition comparison. Fast gates pass, mypy clean, lint-imports all six contracts KEPT (shared-is-leaf), test taxonomy pass. Full-suite pass deferred to the batch end per plan batch mode. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/22_mcp/mcp_04_04_mdq.md` (row 15) N/A: docs task-scope mapping handled by the plan's doc procedure (row 15 records the empty-index-over-rows condition as not ready, row 16 records the condition-to-capability mapping). |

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
- **Requirement ID**: REQ-005 (an unexpectedly empty FTS index is not ready)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `scripts/mcp_servers/mdq/mdq_security_validation.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`