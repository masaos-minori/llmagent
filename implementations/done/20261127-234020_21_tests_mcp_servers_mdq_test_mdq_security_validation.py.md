# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_security_validation.py

## Goal

Move the fixture DDL onto the new canonical shape so the minimal documents shape this file builds
still satisfies the redesigned stale SQL after the documents column rename (REQ-001, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirement: REQ-001. Acceptance criterion: AC-4.

## Assumptions
- Lightweight fill: the change is confined to the fixture DDL strings, with no public-contract,
  persistence, or security impact.
- The column names come from seq 01 in `scripts/mcp_servers/mdq/db_schema.py`; the redesigned stale
  SQL comes from seq 03.
- Cross-plan overlap: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` also targets this
  file. Compatible ordering overlap — this plan owns the fixture shape and 010 adds only the
  characterization marker; this plan executes first.

## Design decisions
- The fixture stays the smallest shape `check_health()` accepts, so only the column names change;
  the posture assertions are unchanged.

## Alternatives considered
- N/A: fixture alignment only.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_security_validation.py`

### Procedure
- Rename `content_hash` to `path_mtime_fingerprint` (new) in the `documents` fixture DDL at lines
  68-69 at HEAD (not 66-67 as first written) and add `source_content_hash` (new).
- Add `section_content_hash` (new), `is_truncated` (new), and `original_char_count` (new) to the
  `chunks` fixture DDL at lines 72-73 at HEAD (not 71 as first written), in the canonical order.

### Method
- The fixture is the shape the health path reads through `check_health()` at lines 399, 412, and 425 at
  HEAD (not 381, 394, 406 as first written; those are the three tests that build the fixture, and
  `check_health()` is reached through the `/health` endpoint rather than called directly here), so it
  must match the canonical shape the redesigned stale SQL queries.

### Details
- No assertion changes: this file pins the posture, not the hash semantics.
- Recorded during execution: the fixture keeps its `id INTEGER PRIMARY KEY AUTOINCREMENT` column and its
  plain `chunks_fts` probe table, so only the documents and chunks column names move. Before the change
  the stale query on this fixture raised `no such column: path_mtime_fingerprint` and the health read
  returned `None` through `sqlite3.OperationalError`; after it the query runs and the fixture row is
  classified through the same state case the health read uses.

## Compatibility considerations
- N/A: test fixture only.

## Security considerations
- N/A: test fixture only; the posture assertions are unchanged.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_security_validation.py`

## Completion criteria
- The fixture matches the canonical shape and the health calls through it still return the posture
  (AC-4).

## Out of Scope
- The canonical DDL itself (seq 01); the stale-state definitions (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-202943 | 20261128-202943 | files: tests/mcp_servers/mdq/test_mdq_security_validation.py. The documents fixture DDL is at lines 68-69 at HEAD (66-67 as first written) and the chunks fixture DDL at 72-73 (71 as first written); content_hash became path_mtime_fingerprint plus source_content_hash, and chunks gained original_char_count, is_truncated, section_content_hash in the canonical order. The fixture keeps its AUTOINCREMENT id column and its plain chunks_fts probe table, which is what the FTS5 probe case needs. Method citation corrected: the three tests that build the fixture are at 399, 412, 425 at HEAD (381, 394, 406 as first written); check_health() is reached through the /health endpoint, not called directly in this file. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | 33 passed. Gates Pass on the changed file; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_module_size Pass; run_validation_gates.py fast mode all Pass. Completion criteria: the fixture matches the canonical shape and the health calls through it still return the posture. Verified by running STALE_STATE_SQL_CASE and ORPHAN_CHUNK_SQL_CONDITION against both shapes: the new fixture shape classifies its row (unknown for the empty fingerprint) while the old shape raised 'no such column: path_mtime_fingerprint', so before the change the health read returned None through OperationalError instead of reading the fixture. No assertion changes. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Requirement ID**: REQ-001 (fixture DDL must move with the canonical shape)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_security_validation.py`