# Implementation Procedure — tests/mcp_servers/mdq/test_index_delete.py

## Goal

Move the fixture inserts onto the new canonical shape so the delete tests insert the columns the
canonical DDL defines (REQ-001, REQ-002, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002. Acceptance criterion: AC-4.

## Assumptions
- Lightweight fill: the change is confined to the fixture insert statements, with no
  public-contract, persistence, or security impact.
- The column names come from seq 01 in `scripts/mcp_servers/mdq/db_schema.py`.
- Cross-plan overlap: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md` and
  `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` also target this file. Compatible
  ordering overlap — this plan owns the fixture shape, 005 adds the delete-path atomicity cases,
  and 010 adds only the characterization marker; this plan executes first per the dependency bullets.

## Design decisions
- The fixture helper inserts keep their placeholder values and gain the new columns with values
  that satisfy `NOT NULL`, so the delete assertions are unchanged.

## Alternatives considered
- N/A: fixture alignment only.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_index_delete.py`

### Procedure
- Extend the `documents` insert at line 42 with `path_mtime_fingerprint` (new) and
  `source_content_hash` (new).
- Extend the `chunks` insert at line 52 with `section_content_hash` (new), `is_truncated` (new),
  and `original_char_count` (new).
- Keep the FTS assertion at line 109 unchanged: `chunks_fts` keeps `content_hash`.

### Method
- The insert helpers are the only place the fixture shape is written, so one change per helper
  covers every test in the file.

### Details
- The placeholder hash values stay single-character strings; the new columns are hashes and counts,
  so the added values are placeholder strings and 0.

## Compatibility considerations
- N/A: test fixture only.

## Security considerations
- N/A: test fixture only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_index_delete.py`

## Completion criteria
- The fixture inserts match the canonical shape with the new columns (AC-4).

## Out of Scope
- The canonical DDL itself (seq 01); delete-path transaction atomicity (mdqmcp005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-201744 | 20261128-201744 | files: tests/mcp_servers/mdq/test_index_delete.py. _insert_document gains path_mtime_fingerprint ('fp') and source_content_hash ('h'); _insert_chunk gains section_content_hash ('h'), original_char_count (0), is_truncated (0). The FTS assertion at line 109 is unchanged: chunks_fts still holds content_hash, so the 'h' match keeps working through the chunks_ad trigger. Citations matched HEAD exactly. original_char_count stays 0 so the row does not read as truncated against char_count's default 0. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | 10 passed (was 5 failed / 10 at HEAD). Gates Pass on the changed file; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_module_size Pass; run_validation_gates.py fast mode all Pass. With this cycle the fixture-drift failures are closed: tests/mcp_servers/mdq is 551 passed / 0 failed under the targeted markers, against 521 passed at HEAD. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Requirement ID**: REQ-001, REQ-002 (fixture inserts must move with the canonical shape)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `tests/mcp_servers/mdq/test_index_delete.py`