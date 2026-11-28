# Implementation Procedure — scripts/mcp_servers/mdq/health_check.py

## Goal

Health reports the shared stale-state set as per-state counts while `stale_document_count` keeps its
current meaning as the count of documents in the stale state (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirement: REQ-004 (health and outline use the same state definitions). Acceptance criterion:
AC-3.

## Assumptions
- Full form: this row changes the `/health` response shape.
- Corrected during verification: the response body does not change. The per-state counts are
  database-wide counts, and REQ-003 keeps database-wide counts out of the health body, so the new key
  is added to the index-stats block `build_mdq_posture()` consumes, not to the body's details dict. If
  the owner intends the counts to be readable through `/health`, that conflicts with REQ-003 and with
  the tests that assert the stale keys are absent from the body
  (`tests/mcp_servers/mdq/test_mdq_health.py` line 198,
  `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` line 314); those tests keep passing under the
  reading used here. Blocking for the plan owner to confirm.
- The state vocabulary and the state function come from seq 03; this document uses them and does
  not redefine them.
- `tests/mcp_servers/mdq/test_mdq_health_stale.py` is this row's companion.

## Design decisions
- `_check_stale_documents()` (line 94 at HEAD, not 48 as first written; the Plan row cites 98)
  becomes the state-count function and returns the per-state counts; the key `stale_document_count`
  (published at line 158 at HEAD, not 110 as first written) stays an integer count of documents in
  the stale state. The key lives in `_collect_index_stats()`, the block the posture reads, not in the
  health body.
- The per-state counts are published under a new key `stale_state_counts` (new), additive to that
  block, so no existing key changes type.

## Alternatives considered
- Replace `stale_document_count` with the state map: rejected, because the Plan preserves that key
  as the stale-state count and existing consumers read it.

## Implementation
### Target file
`scripts/mcp_servers/mdq/health_check.py`

### Procedure
- Rewrite `_check_stale_documents()` (line 94 at HEAD) to count per state through seq 03's
  `STALE_STATE_SQL_CASE` (the per-state view of the redesigned `STALE_SQL_CONDITION`) and return the
  state counts.
- Add `stale_state_counts` (new) to the block returned by `_collect_index_stats()` (line 158 at HEAD)
  and keep `stale_document_count` as the stale-state count, read as the `stale` entry of the same
  counts.
- The inconsistent state is counted through `ORPHAN_CHUNK_SQL_CONDITION` (new), because the documents
  table alone cannot show it.

### Method
- The function keeps returning `None` when the `documents` table is missing, so the schema-error
  path and the existing key-presence behavior are unchanged. The documents query runs first, so the
  `None` result comes from the missing table, not from the orphan-chunk query.

### Details
- Per-state counts are additive: the sum of the state counts equals the number of document rows,
  plus the orphan-chunk count for the inconsistent state.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_health_stale.py`
  - Procedure: move the fixture DDLs onto the new canonical columns (lines 24-35 and 36-55),
    assert the per-state counts, and keep the preserved `stale_document_count` semantics asserted
    at line 105; the corrupt-database case keeps its `None` expectation.
  - Recorded during execution: the fixture DDLs are replaced by `create_production_tables()`, the
    single source of the canonical shape, so the fixture cannot drift from `db_schema.py`. The counts
    are asserted through `_check_stale_documents()` instead of a re-implemented SQL string, and the
    preserved key is asserted through `_collect_index_stats()` (line 105 at HEAD is the fixture
    INSERT, not an assertion). Added the unknown-state case (empty hash fields with a stale
    timestamp) and the orphan-chunk case, plus the sum-of-counts check. 9 passed.

## Compatibility considerations
- The response gains one key; `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` (seq 13) and
  `tests/mcp_servers/mdq/test_mdq_security_validation.py` (seq 21) are the consumers that pin the
  existing keys and fixture shape.

## Security considerations
- N/A: counts only; no path or value is exposed beyond the existing keys.

## Rollback considerations
- N/A: revert the commit; the state counts depend on the seq 01 columns and the seq 03 vocabulary.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health_stale.py tests/mcp_servers/mdq/test_mdq_health_endpoint.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- Health publishes per-state counts and `stale_document_count` remains the stale-state count
  (AC-3), from the same definitions outline uses.

## Out of Scope
- The state-set definition (seq 03); the outline reader (seq 04); readiness reporting added by the
  mdqmcp001 plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-195447 | 20261128-195447 | files: scripts/mcp_servers/mdq/health_check.py. _check_stale_documents() returns dict[str, int] | None per state, counting through STALE_STATE_SQL_CASE and the orphan-chunk condition; stale_document_count stays the stale entry, and stale_state_counts is added to the index-stats block the posture reads. The health body is unchanged, per the corrected assumption. Citations corrected: 48->94, 110->158. |
| 2 | Add or update tests per Validation plan | Completed | 20261128-195447 | 20261128-195447 | Companion `tests/mcp_servers/mdq/test_mdq_health_stale.py` companion tests/mcp_servers/mdq/test_mdq_health_stale.py: fixture DDLs replaced by create_production_tables(); per-state counts asserted through the module function; preserved key asserted through _collect_index_stats(); added the unknown-state, orphan-chunk, and sum-of-counts cases; the corrupt-database case keeps its None expectation. 9 passed. test_mdq_health.py (8) and test_mdq_health_endpoint.py (17) also pass with the change, so the key-presence assertions and the no-database-wide-count assertion in the body are unaffected. The endpoint file still builds its own old-shape fixture DDLs; that is seq 13's scope. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | gates Pass on changed files; ruff format/check clean (the import block was reordered by ruff isort); mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; lint-imports 6 kept; bandit clean on the changed module (B608 warnings are the pre-existing nosec annotations); check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings Pass; run_validation_gates.py fast mode all Pass. Targeted run tests/mcp_servers/mdq: 7 failed / 539 passed, all 7 fixture-driven in seq 11 (2) and seq 15 (5); baseline at HEAD was 521 passed. stale_detector on this procedure: not stale. Table repair: this table carried duplicate copies of rows 2-4 and stale Pending copies of rows 2-4, and row 1 had been written after them; the duplicates were removed and the table rebuilt in template order with the recorded notes restored. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261128-195447 | 20261128-195447 | `docs/22_mcp/mcp_04_04_mdq.md` (seq 18) N/A: docs are seq 18, 19, 20 scope; no doc edited in this cycle. The health body wording in docs/22_mcp/mcp_04_04_mdq.md is seq 18's responsibility, and the per-state counts are not exposed through /health under the reading used here. |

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
- **Requirement ID**: REQ-004 (health reports the shared state set)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`, `tests/mcp_servers/mdq/test_mdq_health_stale.py`