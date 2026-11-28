# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_health.py

## Goal

Move the fixture DDLs onto the new canonical shape so the health tests build the shape the
canonical DDL defines (REQ-001, REQ-002, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002. Acceptance criterion: AC-4.

## Assumptions
- Lightweight fill: the change is confined to the fixture DDL strings, with no public-contract,
  persistence, or security impact.
- The column names come from seq 01 in `scripts/mcp_servers/mdq/db_schema.py`.
- Cross-plan overlap: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md` and
  `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` also target this file. Compatible
  ordering overlap — this plan owns the fixture shape, 006 adds the FTS5 identity assertions, and
  010 adds only the characterization marker; this plan executes first per the dependency bullets.

## Design decisions
- Only the column lists change; the fixture tables stay minimal so the negative cases (missing
  table, probe column) keep testing the same conditions.

## Alternatives considered
- N/A: fixture alignment only.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_health.py`

### Procedure
- Add the new columns to the `documents` fixture DDL at line 35 at HEAD (not 30 as first written) and
  the `chunks` fixture DDL at line 47 at HEAD (not 52 as first written).
- The `chunks_fts` fixture DDL at line 70 at HEAD (not 66 as first written) keeps `content_hash` and
  gains no new column: the FTS5 identity is mdqmcp006's scope.

### Method
- The fixture DDL strings are the shape the health check reads, so they must match the canonical
  constants from seq 01 exactly. Recorded during execution: "exactly" is read as carrying the same
  columns, because this fixture keeps its `id INTEGER PRIMARY KEY AUTOINCREMENT` column, its plain
  `chunks_fts` table (the probe-column case needs a regular table), and its trigger stubs. Shape
  equality with the canonical constants is asserted by `tests/mcp_servers/mdq/test_db_schema.py`,
  seq 01's companion.

### Details
- No assertion changes: this file pins table and column presence only.
- Recorded during execution: no test here asserts the new columns by name, so the alignment keeps the
  fixture the same shape the health read queries; before the change the stale query on this fixture
  failed through `sqlite3.OperationalError` and returned `None`. 8 passed, unchanged.

## Compatibility considerations
- N/A: test fixture only.

## Security considerations
- N/A: test fixture only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health.py`

## Completion criteria
- The fixture shape matches the canonical DDL with the new columns (AC-4).

## Out of Scope
- The canonical DDL itself (seq 01); the FTS5 definition comparison (mdqmcp006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-201513 | 20261128-201513 | files: tests/mcp_servers/mdq/test_mdq_health.py. documents fixture gains path_mtime_fingerprint and source_content_hash (content_hash removed); chunks fixture gains original_char_count, is_truncated, section_content_hash in the canonical order; chunks_fts unchanged. Citations corrected: 30->35, 52->47, 66->70. The fixture keeps its AUTOINCREMENT id column, plain chunks_fts table, and trigger stubs, so the columns match without the fixture becoming the canonical shape. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | 8 passed. Gates Pass on the changed file; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_module_size Pass; run_validation_gates.py fast mode all Pass. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_health.py`