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
| 1 | Add the canonical tables to the fixture DDL and the boundary allow-set | Pending | — | — | Names follow `UNK-05` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
