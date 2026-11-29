# Implementation Procedure — scripts/mcp_servers/mdq/health_check.py

## Goal

Make readiness prove the stored FTS5 definition and the trigger synchronization, publish the
canonical identity through the health body `details` map, and report the readiness conditions through
the closed capability vocabulary (REQ-001, REQ-002, REQ-003, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001, REQ-002, REQ-003, REQ-006. Acceptance criteria: AC-1, AC-2.

## Assumptions
- Full form: this row changes what `/health` guarantees, which is a public contract for the health
  registry and its consumers.
- The functional probe runs against a scratch in-memory apply of the canonical DDL; the live store is
  only inspected, so readiness never writes (Plan Assumption, and the transaction it would need is
  mdqmcp005's scope).
- The identity is read from `scripts/shared/mdq_schema.py` (new) through `scripts/mcp_servers/mdq/db_schema.py`
  (row 1); this document does not compute it.
- The five readiness names stay internal condition names; no state or reason code is added
  (UNK-02), so the mapping is recorded in the docs row, not in the contract.
- `tests/mcp_servers/mdq/test_mdq_fts_schema.py` (row 6) is a Plan row with its own document, so it is
  not listed as a companion here.

## Design decisions
- Readiness compares the stored statement text and the normalized trigger SQL through the shared
  fingerprint comparison (row 2) rather than by name sets.
- The condition name is published as a `details` entry; `ready` continues to be derived from the
  dependency map in `scripts/mcp_servers/health_response.py` (line 65), so no new vocabulary is
  invented.

## Alternatives considered
- Probe rows in the live store: rejected (inspect-only rule, and a probe write would need a
  transaction owned by mdqmcp005).
- Add readiness names as capability states: rejected; the contract owner's decision is required
  (UNK-02).

## Implementation
### Target file
`scripts/mcp_servers/mdq/health_check.py`

### Procedure
- Replace the name-set checks in `_check_schema_health` (lines 124-155): the table-name checks at
  lines 134-139 and the trigger-name checks at lines 141-145 become a comparison of the stored FTS5
  statement text and the normalized trigger SQL against the canonical text.
- Add the functional insert, update, and delete probe on a scratch apply of the canonical DDL, and keep
  the live probe read-only. `apply_ddl_in_memory` strips virtual statements so no extension is loaded,
  which leaves the probe without the FTS5 table, so the scratch apply executes
  `MDQ_CREATE_STATEMENTS` as written instead.
- In `_collect_dependencies` (line 187), add the identity to `details` (line 201) and the readiness
  condition name to the same map, under the keys `mdq_schema_id` and `readiness_condition`.

### Method
- The scratch apply is opened, probed, and closed inside the same call, so the production connection
  used at lines 215-226 is never written to. The probe row needs its parent `documents` row, because
  the canonical `chunks` statement carries a foreign key.
- A drift, a no-op trigger, or an empty FTS index over rows produces a dependency entry, which is what
  makes `ready` false; the condition name only labels which case it is.
- Order inside the check: the definition comparison first, so a shape deviation keeps the `db_schema`
  key the name checks used; the read-only live query probe second, so a table that cannot answer the
  FTS5 query keeps its own `fts5` key; then the functional probe on the same key. The live probe's
  except type is widened from `OperationalError` to `DatabaseError`, because an FTS5 index corruption
  is a `DatabaseError` and must be reported as a condition, not raised.

### Details
- Condition names are the snake_case form of the five Plan names: `healthy`, `rebuild_in_progress`,
  `degraded`, `inconsistent`, `failed`. They are published as a `details` value, not as a capability
  state or a reason code.
- Mapping: healthy to the `ok` capability state, rebuild in progress and degraded to `degraded`,
  inconsistent to `degraded`, failed to `unavailable`, so no state or code is added (UNK-02). A reason
  code is carried only when the condition blocks readiness: no member of the closed reason vocabulary
  names the stale-document or orphan-chunk case, so those conditions report a state with no reason code.
- Condition decision rule (the Plan states the names, not the rule): failed is the definition or probe
  refusal; rebuild_in_progress is the FTS index holding no rows while documents or chunks exist;
  inconsistent is an FTS row count that does not match the chunks rows or an orphan chunk; degraded is
  documents in the stale or missing state; healthy is none of these.
- The existing health keys (`service`, `database`, `allowed_dirs_count`, `deny_all`, the index counts)
  keep their names and positions; the two new keys are additive.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`
  - Procedure, corrected against HEAD: the plain-table fixtures are not gone. `FTS_SQL` (line 53) is a
    plain `CREATE TABLE chunks_fts`, `FULL_TRIGGERS` (line 67) holds trigger names, and `_create_db`
    (line 70) writes no-op trigger bodies, so no fixture can pass the definition comparison. Move the
    fixtures onto the canonical statements read from `scripts/shared/mdq_schema.py` (row 19), with the
    missing-element cases selecting the statements they exclude. The `details` subset assertion
    (line 215) must gain `mdq_schema_id` and `readiness_condition`.
  - Add the two new `details` keys as assertions on the aligned fixture, and give the `fts5` key its own
    case: an FTS5 table whose index cannot answer the probe query, because the plain-table case at
    line 262 now refuses on `db_schema` as a shape deviation.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_health_endpoint.py` — readiness refuses a
    plain table named `chunks_fts` and the preserved keys are still present.

## Compatibility considerations
- Overlap with the mdqmcp001 plan on this file and on `docs/22_mcp/mcp_04_04_mdq.md` is a compatible
  ordering overlap: this Plan executes after it per the dependency bullets.
- The health body gains entries; consumers that read only the existing keys are unaffected.
- Blast radius beyond the companion: `tests/mcp_servers/mdq/test_mdq_health.py` (row 11) and
  `tests/mcp_servers/mdq/test_mdq_security_validation.py` (row 20) keep plain-table `chunks_fts`
  fixtures with no-op trigger bodies, so their ready-path tests fail until those rows move the fixtures
  onto the canonical statements. Row 11's claim that the existing `details` assertions stay valid cannot
  hold, because its subset assertion must gain the two new keys; row 20's claim that the fixture is
  unchanged covers only the stats, not the shape. The four failures are recorded as the expected
  intermediate state, not fixed here.

## Security considerations
- The published identity is a hash of canonical DDL text; no path, secret, or row content is added to
  the health body, consistent with the non-sensitive health shape mdqmcp001 defines.

## Rollback considerations
- Reverting restores the name-based checks; a store that was refused under the definition comparison
  is accepted again, so no data change is involved.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_fts_schema.py tests/mcp_servers/mdq/test_mdq_health_endpoint.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- A plain table named `chunks_fts` or a no-op trigger cannot pass readiness (AC-1); the identity and
  the condition name appear in the health body `details` map (AC-2).

## Out of Scope
- The posture status change for an empty FTS index (row 5); the fingerprint comparison itself
  (row 2); the identity computation (row 19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-133026 | 20261129-133026 | Phase 2 and Phase 4 Phase 2 implemented with the corrected citations (124-155, 134-139, 141-145, 187, 201, 215-226 verified against HEAD before the change). Name sets replaced by the shared definition comparison; the read-only live FTS5 query probe keeps its own key and its except type is widened to DatabaseError so an index corruption is a reported condition; the functional insert/update/delete probe runs on a scratch apply. `apply_ddl_in_memory` could not be used for the probe because it strips virtual statements, so the scratch connection applies MDQ_CREATE_STATEMENTS as written; the probe row needs its parent documents row because the canonical chunks statement carries a foreign key. Details keys are `mdq_schema_id` and `readiness_condition`, condition values are snake_case names, and the decision rule is the user-confirmed option A; the identity is read through `mcp_servers.mdq.db_schema` per row 1. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-133026 | 20261129-133026 | Companion `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` Test Classification: the companion's ready-true test is the Phase 1 characterization pin of the name-only pass, and this row flips it by moving the fixture onto the canonical statements; the added cases assert new behavior (AC-2). Companion work actually required, unlike the document's claim: fixtures now read the canonical statements from shared.mdq_schema, `_create_db` takes statements instead of trigger names, the details subset assertion gains the two new keys, and the `fts5` key is pinned by a new case (an FTS5 table whose index cannot answer the query) because the plain-table case refuses on `db_schema` as a shape deviation. 21 tests pass. Expected intermediate red left for later members: tests/mcp_servers/mdq/test_mdq_health.py (row 11) 2 failures and tests/mcp_servers/mdq/test_mdq_security_validation.py (row 20) 2 failures, both from plain-table fixtures with no-op trigger bodies that those rows move onto the canonical definitions. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-133026 | 20261129-133026 | Targeted run: test_mdq_health_endpoint.py 21 passed. Fast gates pass (module size, docstrings, test taxonomy, docs gates, ruff format/check), mypy clean, `lint-imports` reports all six contracts KEPT including shared-is-leaf, test taxonomy pass. Full-suite pass deferred to the batch end per plan batch mode. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/22_mcp/mcp_04_04_mdq.md` (row 15), `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (row 16) N/A: docs task-scope mapping handled by the plan's doc procedure (row 15 records the readiness guarantee and the published identity, row 16 records the condition-to-capability mapping). The condition decision rule recorded in Execution Status step 1 is the rule the docs row documents. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-006 (readiness proves the definition, probes
  synchronization, publishes the identity, maps onto the closed vocabulary)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`