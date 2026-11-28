# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_schema_migration.py

## Goal

Move the fixture DDLs onto the new canonical shape so the schema-recreation and production-writer
contract tests assert the new columns (REQ-001, REQ-002, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002. Acceptance criterion: AC-4.

## Assumptions
- Lightweight fill: the change is confined to the fixture functions and the fixture inserts, with
  no public-contract, persistence, or security impact.
- The column names come from seq 01 in `scripts/mcp_servers/mdq/db_schema.py`.
- Cross-plan overlap: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` also targets this
  file. Compatible ordering overlap — that plan adds only the `pytestmark` characterization marker
  here, and this plan owns the fixture shape; this plan executes first.

## Design decisions
- The fixture DDL is written from the canonical constants rather than hand-copied, so the fixture
  cannot drift from the canonical shape.

## Alternatives considered
- N/A: fixture alignment only.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_schema_migration.py`

### Procedure
- Add the new columns to the `documents` fixture DDL at line 27 and the `chunks` fixture DDL at
  line 37 at HEAD (not 46 as first written). Both are executed from the canonical constants
  `_DOCUMENTS_DDL` and `_CHUNKS_DDL` instead of a hand-copied block.
- Extend the fixture inserts at lines 112 and 118 at HEAD (not 107 and 113 as first written; 107 is
  the hash computation the inserts use) with the new columns. `test_upsert_document` (line 327 at
  HEAD) inserts the `documents` row directly and moved onto the same columns.

### Method
- The writer contract test keeps computing the stored hash from the content it inserts and adds the
  source hash and section hash values, so the two hash columns are asserted as distinct values.
  The insert helper takes the pre-truncation text as an optional argument for that case.

### Details
- The FTS trigger fixtures are unchanged: the FTS5 identity is mdqmcp006's scope.
- Recorded during execution: the assertion on `documents.content_hash` (line 187 at HEAD) cannot stay,
  because the canonical shape has no such column. It became the source-bytes test, and the distinct
  hash values are asserted through a truncated-section insert, so the AC-4 pair (source hash from
  bytes, distinct section hash) is proven.

## Compatibility considerations
- N/A: test fixture only.

## Security considerations
- N/A: test fixture only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_schema_migration.py`

## Completion criteria
- The fixture shape matches the canonical DDL, and the writer contract test records a source hash
  from bytes plus a distinct section hash (AC-4).

## Out of Scope
- The canonical DDL itself (seq 01); the FTS5 definition comparison (mdqmcp006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-201141 | 20261128-201141 | files: tests/mcp_servers/mdq/test_mdq_schema_migration.py. The documents/chunks fixture DDLs are executed from _DOCUMENTS_DDL and _CHUNKS_DDL; the FTS5 definition and the trigger stubs are unchanged per Details. The insert helper carries path_mtime_fingerprint, source_content_hash, section_content_hash, original_char_count, is_truncated and takes the pre-truncation text as an optional argument. Citations corrected: 46->37, 107->112, 113->118; test_upsert_document moved onto the same columns, and the documents.content_hash assertion became the source-bytes test plus the distinct-hash case. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | 12 passed (was 2 failed / 11 passed at HEAD). Gates Pass on the changed file; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_module_size Pass; run_validation_gates.py fast mode all Pass. The docstring names the requirement source; the issue is archived at issues/done/ while the procedure cites the pre-archive path issues/, which the checker accepts. Remaining mdq targeted failures: 5 in test_index_delete.py (seq 15). stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Requirement ID**: REQ-001, REQ-002 (fixture DDL must move with the canonical shape)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_schema_migration.py`