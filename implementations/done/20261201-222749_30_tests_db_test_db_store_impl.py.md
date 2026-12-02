# Assert the Canonical Shape in the Store Implementation Tests

## Goal

Make the store tests that create and query the Memory fixtures assert the canonical event, FTS, and Vector shape,
while the legacy read-path assertions continue to describe the additive shape (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/db/test_db_store_impl.py` changes.
- The store read path is the `scripts/agent/memory/store.py` row; the statements it executes are the
  `scripts/agent/memory/sql_constants.py` row.

## Assumptions

- The canonical table names follow `UNK-05` through the DDL row; the test asserts the names the DDL declares rather
  than naming a table of its own.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes, and the legacy fixtures
  stay because the legacy DDL items remain declared.
- The retention assertions that reference `delete_memories_before` stay unchanged, since retention policy is amem005's
  scope.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- The canonical read assertions are added beside the existing ones, so the legacy `MemoryEntry` shape test continues to
  pass until the amem008 cutover.
- The fake connection fixtures keep their current call-recording shape, so the statement assertions still describe what
  the write path sends.

## Alternatives considered

- Move the canonical assertions into a new test file: rejected, this file is the row the Plan assigns for the
  store-shape tests, and a second file would split the same contract.

## Implementation
### Target file
`tests/db/test_db_store_impl.py`

### Procedure

- Add the canonical-shape fixtures for the event, FTS, and Vector tables and assert the canonical read returns the
  canonical DTO through `row_to_event` (new).
- Keep the existing `memories`, `memories_fts`, `memories_vec`, and `memory_links` fixture assertions and the retention
  call assertions.

### Method

- Fixture and assertion additions only; the `_FakeDB` helper and the existing test classes stay in place.

### Details

- The canonical fixtures are built from the canonical DDL names, so the assertions resolve against the DDL row's shape.
- An embedding-failure case asserts that an FTS-only canonical event survives, which is the behavior the write row
  declares.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `tests/agent/memory/test_memory_store.py` is the companion of the store row and asserts the same shape through the
  agent-layer store, so the two rows must agree on the canonical names.

## Security considerations

- N/A: test fixtures only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The store implementation tests assert the canonical shape for the event, FTS, and Vector tables, and the legacy
  assertions still pass.

## Out of Scope

- The store read path (`scripts/agent/memory/store.py`), the statement constants (`sql_constants.py`), retention
  policy (amem005), and the table names (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical-shape fixtures and read assertions | Completed | 20261202-164738 | 20261202-164738 | Deviation: the name test compares the fixture's sqlite_master names with the names read out of the canonical builder, so no canonical name is written in this file; sqlite's own bookkeeping table and each fts5 table's shadow tables are the only names the DDL text does not declare. The canonical and legacy name groups are read from the statement constants rather than named in the test. Deviation: the fixture is the session DDL with a plain stand-in for each vec0 table, following the pattern the sibling db test files use, so it builds without the extension. Deviation: the read assertion reads with column-name access, the way the store read path opens the connection, because the mapping helper treats the row as a mapping. Deviation: cases beyond the Details are added because the write row's coverage gap is owned by this row per its recorded note, so the write path is run against the fixture through save_event, write_relation, and increment_recurrence, including the embedding-failure case, the postcondition refusal, and a relation failure reported as a relation failure while the event stands; the existing helper with BEGIN IMMEDIATE is reused for the own-connection cases. The recurrence own-connection branch is left unexercised: one case per own-connection entry point is enough for the shape. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-164738 | 20261202-164738 | tests/db/test_db_store_impl.py: 49 passed (11 added). Impact-selected run: 49 passed; the legacy fixture and retention assertions are unchanged. Gates pass. No docs change: docs/00_index.md has no task-scope row for the store-test scope. |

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
- **Related target files**: `tests/db/test_db_store_impl.py`
