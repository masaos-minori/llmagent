# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_security_validation.py

## Goal

Move the empty-FTS-index assertion from WARNING to FAILED, since only FAILED blocks Ready (REQ-005,
AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-005 (an unexpectedly empty FTS index is not ready). Acceptance criterion: AC-4.

## Assumptions
- Full form: this row is the assertion that pins the current outcome, so its change is the record of the
  new contract rather than a mechanical fix of a broken test.
- The status change itself is implemented by row 5 (`scripts/mcp_servers/mdq/mdq_security_validation.py`);
  this document changes only the test file.
- `scripts/shared/security/result_dto.py` line 98 ("Only FAILED blocks Ready") is the statement the
  assertion change pins as AC-4; the document cited line 109, which is the `FAILED` enum member, not the
  Ready rule.
- The plain-table `chunks_fts` and no-op trigger stubs in `_create_db` (line 62) are shapes the definition
  comparison refuses, so the health tests that read the posture through the real schema check cannot pass on
  the old fixture. The fixture is moved onto the canonical statements from `scripts/shared/mdq_schema.py`
  (row 19), which is what makes those two tests pass for the right reason.
- The reason code stays `REASON_DEPENDENCY_UNREACHABLE`, which is already in the closed vocabulary, so no
  code is added.

## Design decisions
- The test name `test_empty_index_over_documents_is_a_warning` (line 294, assertion at 298) no longer
  describes the outcome, so it is renamed to `test_empty_index_over_documents_is_failed`: the case asserts the
  check status, and `failed` is the word the contract uses. The readiness consequence is named in the posture
  case, which becomes `test_empty_index_failure_makes_the_posture_not_ready`, so each name states the level it
  asserts. This is the rename the document asked for, split by level.
- The reason-code assertion is kept, so the pin covers both the status and the code.
- Two class docstrings state outcomes that the change removes: `TestIndexAvailable` said the empty index is
  "a finding, not a policy violation", and `TestPostureOutcome` said an audit-only finding stays non-fatal.
  Both are updated to the outcome the file now pins.

## Alternatives considered
- Keep the name and change only the assertion: rejected, because the name would state an outcome the
  check no longer produces.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_security_validation.py`

### Procedure
- Change the assertion at line 298 from `SecurityCheckStatus.WARNING` to `SecurityCheckStatus.FAILED` and
  rename the test as stated in Design decisions.
- Change the posture case at line 366 (`test_empty_index_warning_keeps_the_posture_validated`), which asserted
  `validated` and `ready` as True for the same stats: with the check at FAILED, both are False, so the case is
  renamed and its assertions are inverted. This is the assertion that pins AC-4 at the posture level.
- Move `_create_db` (line 62) onto the canonical statements from `scripts/shared/mdq_schema.py` (row 19), so
  the health tests that read the real schema check pass on the accepted shape rather than on a fixture the
  comparison refuses.
- Keep the check-id tuple entry at line 53, the `NOT_APPLICABLE` case (lines 288-291), and the OK cases at
  lines 301-304 and 306-309.

### Method
- The fixture stats (`EMPTY_INDEX_STATS`) are unchanged, so only the expected status and the fixture DDL
  change; the fixture applies the canonical statements as they are, so it cannot drift from the comparison it
  has to satisfy.

### Details
- No message assertion exists in this file for the check, so nothing else changes.

## Compatibility considerations
- The other checks in the file assert OK or NOT_APPLICABLE and are unaffected, because the tests supply
  `schema_error` directly; the two `TestHealthEndpointPosture` cases that read the real schema check were
  affected through the fixture and are fixed by moving it onto the canonical statements, not by changing their
  assertions.
- `TestPostureOutcome` had one assertion that contradicted AC-4; it is the one existing assertion inverted
  here, so the statement that the document changes no existing assertion beyond the WARNING case is corrected.
- Test Classification: the file has no taxonomy marker and `tests/mcp_servers/mdq` is not a classified area,
  so the taxonomy gate does not apply. The inverted cases are new-behavior pins, since they assert the outcome
  row 5 introduced.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_security_validation.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The empty-index-over-rows case asserts FAILED (AC-4); the not-applicable and OK cases still pass.

## Out of Scope
- The status change in the check itself (row 5); the bind-gate case, which is in
  `tests/mcp_servers/mdq/test_mdq_health_posture.py` (row 13, companion of row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-142740 | 20261129-142740 | Phase 5 Citations corrected before implementing: the Ready rule is `scripts/shared/security/result_dto.py:98` (the document cited 109, which is the `FAILED` enum member); the test is at line 294 with the assertion at 298 (the document said 292 and 296); the retained OK cases are at 301-304 and 306-309, not 299-302, and the NOT_APPLICABLE case is 288-291; the check-id tuple entry at line 53 verified. Two omissions added to the procedure: the posture case at line 366 asserted validated/ready True for the empty-index stats, which contradicts AC-4 once the check is FAILED, and `_create_db` at line 62 built a plain-table `chunks_fts` with no-op trigger stubs, a shape the definition comparison refuses, so the health tests could not pass on it. Both class docstrings that stated the old outcome were updated. Test Classification: no taxonomy marker and outside CLASSIFIED_AREAS, so the taxonomy gate does not apply; the inverted cases are new-behavior pins. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-142740 | 20261129-142740 | This document is the test row Assertions changed: `test_empty_index_over_documents_is_failed` asserts FAILED with the reason code retained; `test_empty_index_failure_makes_the_posture_not_ready` asserts validated False and ready False; the fixture applies the canonical statements from `shared.mdq_schema`. The bind-gate case stays in the companion file `tests/mcp_servers/mdq/test_mdq_health_posture.py` (row 13), which is where the gate refusal is pinned. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-142740 | 20261129-142740 | Targeted run: 36 passed (33 in this file plus the 3 companion tests in test_mdq_health_posture.py). The 4 failures recorded as expected intermediate red for this row are resolved. ruff check and format clean. Fast gates pass (base master); module size under the 24576 B cap; docstrings pass; taxonomy pass; mock-patch targets pass; lint-imports all six contracts KEPT; mypy clean (484 files). Citation check reports no findings for this document after the corrections. Full-suite pass deferred to the batch end per plan batch mode. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the condition is documented by row 15 N/A: docs task-scope mapping handled by the plan's doc procedure (row 15, which documents the empty-index-over-rows guarantee, and row 16, which records the condition mapping). |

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
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_security_validation.py`