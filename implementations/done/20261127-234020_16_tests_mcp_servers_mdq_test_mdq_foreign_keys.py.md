# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_foreign_keys.py

## Goal

Move the fixture insert onto the new canonical shape so the foreign-key tests insert the columns the
canonical DDL defines (REQ-001, REQ-002, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002. Acceptance criterion: AC-4.

## Assumptions
- Lightweight fill: the change is confined to one insert statement, with no public-contract,
  persistence, or security impact.
- The file builds no fixture DDL of its own: it uses the service connection, so the schema comes
  from the canonical constants of seq 01.
- The column names come from seq 01 in `scripts/mcp_servers/mdq/db_schema.py`.
- Cross-plan overlap: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` also targets this
  file. Compatible ordering overlap — this plan owns the insert shape and 010 adds only the
  characterization marker; this plan executes first.

## Design decisions
- The insert gains the new columns with placeholder values; the `IntegrityError` expectation stays,
  because the refusal is caused by the missing `doc_id`, not by the column list.

## Alternatives considered
- N/A: fixture alignment only.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_foreign_keys.py`

### Procedure
- Extend the `chunks` insert column list at line 108 at HEAD (not 107 as first written; 107 is the
  `conn.execute(` call the insert statement starts on) with `original_char_count` (new),
  `is_truncated` (new), and `section_content_hash` (new), in the canonical order, and add the matching
  values.

### Method
- The insert is the only place this file writes the fixture shape.

### Details
- The added values are placeholder strings and 0, so the row shape is the only change.
- `section_content_hash` is NOT NULL in the canonical shape, so it cannot stay absent; the other two
  have defaults and are added to keep the row shape aligned.

## Compatibility considerations
- N/A: test fixture only.

## Security considerations
- N/A: test fixture only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_foreign_keys.py`

## Completion criteria
- The insert matches the canonical shape with the new columns and the orphan-row refusal still
  holds (AC-4).

## Out of Scope
- The canonical DDL itself (seq 01); the inconsistent-state classification for orphan chunks
  (seq 03 and seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-202018 | 20261128-202018 | files: tests/mcp_servers/mdq/test_mdq_foreign_keys.py. The orphan-chunk insert gains original_char_count (0), is_truncated (0), section_content_hash ('h') in the canonical order; section_content_hash is NOT NULL so it cannot stay absent. Citation corrected: the column list is at line 108 at HEAD, 107 is the conn.execute( call. The file builds no fixture DDL of its own: the schema comes from create_production_tables, matching Assumptions. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | 3 passed. Gates Pass on the changed file; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_module_size Pass; run_validation_gates.py fast mode all Pass. The IntegrityError expectation is unchanged and still holds, so the refusal is caused by the missing doc_id as Design decisions states. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Requirement ID**: REQ-001, REQ-002 (fixture insert must move with the canonical shape)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_foreign_keys.py`