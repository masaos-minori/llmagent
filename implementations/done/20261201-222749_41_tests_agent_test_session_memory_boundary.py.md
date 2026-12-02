# Assert the Canonical Table Names in the Session Memory Boundary Test

## Goal

Make the boundary test that asserts memory operations change only the Memory tables name the canonical tables while
the legacy fixture stays (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_session_memory_boundary.py` changes.
- The behavior under test is owned by the `scripts/agent/memory/store.py` and `scripts/agent/memory/write_ops.py` rows.

## Assumptions

- The canonical table names follow `UNK-05` through the DDL row; the test asserts the names the DDL declares rather
  than inventing one.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes, and the legacy `memory_links`
  fixture stays because the legacy DDL items remain declared.
- The assertion that `memories.session_id` carries no foreign key stays, since provenance is not ownership.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- The boundary allow-set grows with the canonical tables instead of replacing the legacy names, so the cross-domain rule
  is asserted on both shapes.
- The DDL-derived assertion that reads the fixture text stays text-based, so the boundary check does not depend on the
  fingerprint module.

## Alternatives considered

- Assert only the canonical names: rejected, the legacy tables remain part of the persisted shape until the amem008
  cutover, and a boundary test that omits them would not describe the actual databases.

## Implementation
### Target file
`tests/agent/test_session_memory_boundary.py`

### Procedure

- Add the canonical event, FTS, Vector, and relation tables to the fixture DDL and to the boundary allow-set.
- Keep the existing `memories`, `memories_fts`, `memories_vec`, and `memory_links` fixtures and the no-foreign-key
  assertion.

### Method

- Fixture and allow-set additions only; the operation set that the test runs and the change-detection helper stay
  unchanged.

### Details

- A write to a canonical relation row must be reported as a Memory-table change, not as a cross-domain change, which is
  what the allow-set addition asserts.
- Step 3b verification finding (2026-12-02, maintainer decision): this file carries no boundary allow-set and no
  change-detection helper; it asserts the table effects of each operation after it runs. Per the maintainer decision the
  boundary is expressed as a case: the fixture gains the canonical statements read from the session DDL with one plain
  stand-in per vec0 table, and the allow-set and the change detection are introduced here as the sets and the snapshot
  helper the case compares. The hand-written legacy block stays, so the assertion is that the names the fixture adds are
  the canonical names the DDL declares, not that the whole fixture equals the DDL name set.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `tests/deploy/test_init_db_schema_gate.py` and `tools/check_db_separation.py` must name the same canonical tables in
  the same unit.

## Security considerations

- N/A: test fixtures only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_session_memory_boundary.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The boundary test names the canonical tables and still asserts the legacy tables, and memory operations are confined
  to the Memory tables on both shapes.

## Out of Scope

- The store and write paths (`scripts/agent/memory/store.py`, `scripts/agent/memory/write_ops.py`) and the table names
  (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical tables to the fixture DDL and the boundary allow-set | Completed | 20261202-175924 | 20261202-175924 | Files: tests/agent/test_session_memory_boundary.py. The canonical part of the fixture is built from build_session_schema_sql with one plain stand-in per vec0 table, following the rule the session-shape fixtures use, so the names the fixture adds are the names the DDL declares; the hand-written legacy block and the no-foreign-key assertion stay. Deviation: the boundary allow-set and the change-detection helper did not exist in this file, so they are introduced here as the derived sets and the snapshot helper, and the boundary is asserted as three cases: the canonical name set, a canonical relation write that changes only the Memory side, and a session delete that changes only the session side. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-175924 | 20261202-175924 | tests/agent/test_session_memory_boundary.py: 8 passed (3 added). ruff format/check pass; check_docstrings, check_mock_patch_targets, check_test_taxonomy pass; validation gates pass. bandit reports only informational findings for this test file (asserts, and B608 for the snapshot query whose table names come from sqlite_master), and the CI gate scans scripts/ only. Not part of a release unit, so no end-of-unit coverage run. |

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
- **Requirement ID**: `REQ-013` (test coverage of the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/agent/test_session_memory_boundary.py`
