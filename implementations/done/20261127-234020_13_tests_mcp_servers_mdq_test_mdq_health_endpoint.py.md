# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_health_endpoint.py

## Goal

Move the fixture DDLs onto the new canonical shape and keep the `stale_document_count` key-presence
assertion (REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002, REQ-004. Acceptance criteria: AC-3, AC-4.

## Assumptions
- Lightweight fill: the change is confined to the fixture builders and the in-test schemas, with no
  public-contract, persistence, or security impact.
- The column names come from seq 01; the per-state counts come from seq 05.
- Cross-plan overlap: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md` and
  `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md` also target this file. Compatible
  ordering overlap — this plan owns the fixture shape, 006 adds the readiness-condition assertions,
  and 010 adds only the characterization marker; this plan executes first per the dependency bullets.

## Design decisions
- The fixture builders keep their "smallest schema" shape and gain only the new columns, so the
  negative fixtures (no documents, no chunks, no FTS, corrupt FTS) keep testing the same conditions.

## Alternatives considered
- N/A: fixture alignment only.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_health_endpoint.py`

### Procedure
- Add the new columns to the fixture DDLs. Corrected during verification: at HEAD the builders share
  two constants, `DOCUMENTS_SQL` (line 29) and `CHUNKS_SQL` (line 39), so there is one documents
  block and one chunks block, not the six and four blocks first cited (the file was longer when the
  row was written). Every negative fixture uses those constants, so the change is made once.
- Keep the assertion at line 314 at HEAD (not 340 as first written) unchanged. Corrected wording: it
  asserts the stale key is absent from the health body, not present, which is the REQ-003 rule the
  seq 05 reading keeps.

### Method
- The negative fixtures that omit the `documents` table keep their expectation that the stale count
  returns `None`, so only the column list changes.
- The in-test insert at line 299 at HEAD (the documents row the count test creates) moved onto the new
  columns; the chunks insert needs no change.

### Details
- No assertion is added here for the per-state counts; that is the companion of seq 05.
- Recorded during execution: with the fixture columns in place, the stale read now runs on this
  fixture instead of returning `None` through `sqlite3.OperationalError`, so the test exercises the
  real path while still asserting the key is not in the body. 34 passed with
  `test_mdq_health.py` and the seq 05 companion.

## Compatibility considerations
- N/A: test fixture only.

## Security considerations
- N/A: test fixture only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health_endpoint.py`

## Completion criteria
- Every fixture matches the new canonical shape, and `stale_document_count` remains a published key
  (AC-3, AC-4). Per the seq 05 reading the key is published in the index-stats block the posture
  reads, and the health body keeps it out, so "published key" does not mean a body field here.

## Out of Scope
- The per-state count assertions (seq 05's companion); the readiness-condition mapping (mdqmcp006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-201356 | 20261128-201356 | files: tests/mcp_servers/mdq/test_mdq_health_endpoint.py. DOCUMENTS_SQL gains path_mtime_fingerprint and source_content_hash; CHUNKS_SQL gains original_char_count, is_truncated, section_content_hash. The negative builders share the two constants, so the change is made once. The in-test documents insert moved onto the new columns; the assertion at line 314 (absence from the body) is unchanged. Citations corrected: the six documents blocks and four chunks blocks are two constants at HEAD; 340->314. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | 17 passed in this file; 34 passed with tests/mcp_servers/mdq/test_mdq_health.py and the seq 05 companion. Gates Pass on the changed file; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings, check_module_size Pass; run_validation_gates.py fast mode all Pass. With the columns present the stale read now runs on this fixture instead of returning None through OperationalError. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |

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
- **Requirement ID**: REQ-004 (health state reporting), REQ-001, REQ-002 (fixture shape)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`