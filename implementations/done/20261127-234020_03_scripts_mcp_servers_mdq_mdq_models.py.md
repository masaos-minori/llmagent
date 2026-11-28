# Implementation Procedure — scripts/mcp_servers/mdq/mdq_models.py

## Goal

Define the single stale-state vocabulary and the SQL expression that agrees with it, so health and
outline report from one definition (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-004 (one shared stale-state set), REQ-001 and REQ-002 (the persisted-fingerprint
fields the models expose). Acceptance criterion: AC-3.

## Assumptions
- Full form: this row defines the shared vocabulary that seq 04 and seq 05 consume.
- The column names come from seq 01; this document uses them and does not redefine them.
- The state set is a closed vocabulary: fresh, stale, missing, unknown, inconsistent.
- `tests/mcp_servers/mdq/test_mdq_stale_detection.py` is this row's companion.

## Design decisions
- `STALE_STATES` (new) is the closed state set; `classify_stale_state()` (new) maps a stored row
  plus the current filesystem observation to one state, and `is_stale()` (line 469, not 308 as
  first written) stays the boundary predicate used inside it, applied to the current observation.
- `STALE_SQL_CONDITION` (line 474, not 313 as first written) is redesigned against the new columns
  so the SQL agrees with the Python function on the database-observable part; chunks without a
  document row are the inconsistent state, reported through the new `ORPHAN_CHUNK_SQL_CONDITION`
  (new) because a row-level CASE over `documents` cannot see them.
- `OutlineResponse.stale_warning` (line 292, not 240 as first written) carries the state name
  instead of a free-form sentence, so health and outline share the same wording source. The
  vocabulary is defined before the response models so the field can be typed with it.

## Alternatives considered
- Keep `is_stale()` as the only definition and add a separate SQL string: rejected, because two
  definitions drift apart; the companion test is the guard that keeps them equal.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_models.py`

### Procedure
- Add `STALE_STATES` (new), the `StaleState` literal (new), and `classify_stale_state()` (new).
- Redesign `STALE_SQL_CONDITION` (line 474) against `source_content_hash` and
  `path_mtime_fingerprint`, and add `STALE_STATE_SQL_CASE` (new) for the per-state counts and
  `ORPHAN_CHUNK_SQL_CONDITION` (new) for the inconsistent state.
- Change `OutlineResponse.stale_warning` (line 292) to carry the state name.

### Method
- The Python function takes the stored row and the current stat result; the SQL expression covers
  only what the database can observe, so the two agree on the states that do not need a
  filesystem read. Recorded during execution: SQL compares the stored `mtime_ns`, which is the
  observation recorded at index time, so the two readings agree when the stored row still
  describes the file; a row whose stored row was written by the writer is `fresh` in SQL until the
  stored value is updated, which is why the companion test pins the stored-and-observed case.
- The chunk truncation fields are not part of the stale decision: `STALE_SQL_CONDITION` reads only
  the two `documents` hash fields. The Plan row lists REQ-002 for the persisted-fingerprint fields
  the models expose, not for the truncation flag.

### Details
- A chunk with no document row is the inconsistent state; a path that no longer exists is the
  missing state; a stored row whose hash fields cannot be compared is the unknown state.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_stale_detection.py`
  - Procedure: add the same-mtime content change, mtime rollback, deletion, and state-set cases
    with real files; keep the boundary characterization tests and the SQL-versus-Python agreement
    test, extended to the new columns.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_stale_detection.py` — the SQL
    condition agrees with the Python state function for every state.

## Compatibility considerations
- `is_stale()` and `STALE_SQL_CONDITION` consumers are `scripts/mcp_servers/mdq/health_check.py`,
  `scripts/mcp_servers/mdq/mdq_service.py`, and the companion test, all rows of this Plan;
  `tools/stale_detector.py` is not affected (its `is_stale` is the tool's own field).

## Security considerations
- N/A: state vocabulary only.

## Rollback considerations
- N/A: revert the commit; the redesigned SQL depends on the seq 01 columns, so rollback is
  together with that row.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_stale_detection.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The five states are the only stale vocabulary, and the SQL expression and the Python function
  agree on every case the database can observe (AC-3).

## Out of Scope
- Filesystem inspection in outline (seq 04); health reporting (seq 05); the FTS5 identity
  (mdqmcp006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-193540 | 20261128-193540 | files: scripts/mcp_servers/mdq/mdq_models.py. Added StaleState literal and STALE_STATES, classify_stale_state(), STALE_STATE_SQL_CASE, ORPHAN_CHUNK_SQL_CONDITION; STALE_SQL_CONDITION redesigned against path_mtime_fingerprint and source_content_hash; OutlineResponse.stale_warning typed with StaleState. Citations verified against HEAD: is_stale at 469, STALE_SQL_CONDITION at 474, stale_warning at 292 (the doc's 308/313/240 were wrong). Line numbers recorded during execution: the state decision uses the current stat observation, and the NULL branch in the SQL case mirrors the Python guard so the two readings agree on an incomparable row. |
| 2 | Add or update tests per Validation plan | Completed | 20261128-193540 | 20261128-193540 | Companion `tests/mcp_servers/mdq/test_mdq_stale_detection.py` companion tests/mcp_servers/mdq/test_mdq_stale_detection.py updated: kept the boundary characterization tests, extended the SQL-versus-Python agreement test to the new columns and the NULL-row case, added the state-set closure, same-mtime content change, mtime rollback, deletion, and orphan-chunk cases with real files. 17 passed. The two outline tests still pin the current sentence wording and are noted as seq 04's update point. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | gates Pass on changed files; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; lint-imports 6 kept; bandit clean on the changed module; check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings Pass; run_validation_gates.py fast mode all Pass. Targeted run tests/mcp_servers/mdq: 7 failed / 533 passed, all 7 fixture-driven in seq 11 (2) and seq 15 (5); baseline at HEAD was 521 passed. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261128-193546 | 20261128-193546 | `docs/22_mcp/mcp_04_04_mdq.md` (seq 18) N/A: docs are seq 18 (docs/22_mcp/mcp_04_04_mdq.md) scope; no doc edited in this cycle. The state vocabulary wording in the docs is seq 18's responsibility. |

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
- **Requirement ID**: REQ-004 (one shared stale-state set)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`, `tests/mcp_servers/mdq/test_mdq_stale_detection.py`