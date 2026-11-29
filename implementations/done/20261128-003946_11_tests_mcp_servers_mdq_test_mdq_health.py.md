# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_health.py

## Goal

Move the health fixture from a plain table named `chunks_fts` to the real FTS5 definition so the
fixture satisfies the definition comparison, and pin readiness for the aligned fixture (REQ-001,
AC-1).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001 (readiness compares the stored FTS5 definition). Acceptance criterion: AC-1.

## Assumptions
- Full form: the fixture shape is the condition the row pins, so the fixture change is the design, not
  a mechanical alignment.
- The behavior is defined by row 4 (`scripts/mcp_servers/mdq/health_check.py`); this document changes
  only the test file.
- The plan 004 procedure pass (`implementations/20261127-234020_14_tests_mcp_servers_mdq_test_mdq_health.py.md`)
  renamed the canonical shape, but this fixture still carried its own `documents`, `chunks`, and
  `index_state` literals, which are not that shape (`original_char_count` and `is_truncated` were
  nullable), so this row replaces the whole fixture DDL with the canonical statements rather than only
  the FTS5 table form.
- The FTS5 definition in the fixture is the canonical text from `scripts/shared/mdq_schema.py` (new)
  (row 19), not a copy.
- `docs/22_mcp/mcp_04_04_mdq.md` and this file are also target rows of the mdqmcp010 plan; the Plan's
  dependency bullets order this Plan before it, so the overlap is compatible.

## Design decisions
- The fixture applies the canonical statements to the test database instead of writing a plain-table
  `CREATE TABLE`, so the fixture and the canonical source cannot drift.
- Readiness is asserted on the aligned fixture, which is the assertion AC-1 requires, in the form the
  test can actually reach: the condition name in the deny-all tests, `ready` in the state-code tests. The
  existing `details` assertions are otherwise not rewritten.

## Alternatives considered
- Keep the plain-table fixture and assert the refusal instead: rejected, because the file's purpose is
  the health fields, and a fixture that cannot pass readiness would make the readiness outcome
  accidental rather than pinned.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_health.py`

### Procedure
- Replace the fixture DDLs in `_create_test_db` (line 28; the plain-table `CREATE TABLE chunks_fts`
  statement at line 74, with the `chunks_fts` column at line 82) with the canonical statements from
  `scripts/shared/mdq_schema.py` (new), executed on the fixture connection. The whole tuple is applied,
  not only the FTS5 statement, because the fixture's own `chunks` literal was not the canonical shape
  (`original_char_count` and `is_truncated` are nullable there and NOT NULL in the canonical statement),
  so a partial replacement could not pass the definition comparison.
- Add the readiness pin for the aligned fixture in each test that already reads the response body. In the
  deny-all tests the pin is the condition name, not `ready`: the allowlist blocks readiness there
  (`allowlist_empty`, `allowed_dir_invalid`), so the fixture-controlled part of readiness is
  `readiness_condition == healthy`. In the state-code tests the startup passes every other check, so the
  pin is `ready is True`.

### Method
- The fixture applies the canonical statements as they are, so the fixture and the canonical source
  cannot drift; the trigger stubs become the canonical trigger statements. The existing `details`
  assertions stay valid.

### Details
- The trigger stubs the fixture creates are replaced by the canonical trigger statements, which is what
  makes the fixture pass the trigger-SQL comparison as well.

## Compatibility considerations
- The eight tests assert `details` keys only, so the response shape is unchanged except for the two keys
  row 4 adds. The `details` subset assertion at line 189 is an existing assertion that has to gain
  `mdq_schema_id` and `readiness_condition`; without the extension it fails on the two new keys, so the
  earlier statement that no existing assertion changes is corrected here. The readiness pin is new
  coverage on top of it.

## Security considerations
- N/A: test fixture only; no path, permission, or secret handling.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The fixture builds the real FTS5 definition and readiness reports ready for it (AC-1); the existing
  `details` assertions still pass.

## Out of Scope
- The readiness implementation (row 4); the definition comparison (row 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-140721 | 20261129-140721 | Phase 1 Citations corrected before implementing: `_create_test_db` is at line 28, the plain-table statement at 74, the `chunks_fts` column at 82 (the document said 70 and 78). Two content findings applied: the fixture applies the whole canonical tuple rather than only the FTS5 statement, because the fixture's own `documents`/`chunks`/`index_state` literals were not the canonical shape (nullable `original_char_count` and `is_truncated`), so a partial replacement cannot pass the definition comparison; and the plan 004 assumption that this fixture was already on the canonical shape is wrong. Test Classification: no taxonomy marker and outside CLASSIFIED_AREAS, so the taxonomy gate does not apply. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-140721 | 20261129-140721 | This document is the test row Readiness pin added in each of the 8 tests that read the response body, in the form each test can reach: `readiness_condition == healthy` in the four deny-all tests (readiness there is blocked by the allowlist condition, `allowlist_empty` and `allowed_dir_invalid`, so `ready` is False regardless of the fixture), and `ready is True` in the state-code tests where the startup passes every other check. The `details` subset assertion at line 189 gained `mdq_schema_id` and `readiness_condition`; it is the only existing assertion that changed. The canonical statements come from `shared.mdq_schema`, not from a copy. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-140721 | 20261129-140721 | 8 passed (the 2 failures recorded as expected intermediate red for this row are now resolved). ruff check and format clean, imports sorted. Fast gates pass (base master); module size under the 24576 B cap; docstrings pass; taxonomy pass; lint-imports all six contracts KEPT; mypy clean (484 files). Citation check: the document's only line citations (28, 74, 82, 189) were verified against content; the plan's evidence citation for this row (plan row 72, lines 70 and 78) remains frozen. Full-suite pass deferred to the batch end per plan batch mode. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the guarantee is documented by row 15 N/A: docs task-scope mapping handled by the plan's doc procedure (row 15). |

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
- **Requirement ID**: REQ-001 (readiness compares the stored FTS5 definition)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_health.py`