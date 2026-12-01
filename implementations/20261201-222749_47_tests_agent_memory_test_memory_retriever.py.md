# Assert Retrieval Behavior Over the Canonical Shape

## Goal

Make the retrieval tests cover FTS-only retrieval, optional Vector, hybrid merge, the hard repository and branch
filters, ranking, and the current-session exclusion on the canonical event table (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/memory/test_memory_retriever.py` changes.
- The behavior under test is owned by the `scripts/agent/memory/retriever.py`, `scripts/agent/memory/scoring.py`,
  `scripts/agent/memory/rrf.py`, and `scripts/agent/memory/fts_query.py` rows.

## Assumptions

- The canonical table names follow `UNK-05` through the DDL row; the fixtures assert the names the DDL declares rather
  than inventing one.
- The assertion that pins the permissive branch clause must change to a hard-filter assertion, since the retriever row
  makes the clause strict; the empty-value pass-through case is removed.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes, and the legacy fixture
  tables stay because the legacy DDL items remain declared.
- FTS-only cases must not require the sqlite-vec extension, which is what keeps the optional-Vector behavior assertable
  in an in-memory database.

## Design decisions

- The hard-filter cases assert that a row from another repository or branch is not returned, which is the behavior the
  Plan names; the previous pass-through assertion is replaced rather than kept beside it.
- Ranking assertions cover relevance, recency, resolution state, and recurrence, and one case asserts that
  unresolved-failure preference is not applied to an unrelated query.

## Alternatives considered

- Keep the pass-through case as regression coverage: rejected, `AC-04` requires the filters to be hard, so the
  pass-through behavior is no longer the contract.

## Implementation
### Target file
`tests/agent/memory/test_memory_retriever.py`

### Procedure

- Rebuild the fixture DDL on the canonical event, FTS, and Vector tables and replace the permissive-filter assertion
  with the hard-filter cases.
- Add the current-session exclusion case, the FTS-only-with-no-embedding case, the hybrid case, and the ranking cases
  for relevance, recency, resolution state, and recurrence.
- Keep the existing candidate-limit and query-builder assertions.

### Method

- Fixture and case changes only; the fixture factory and the retriever construction helpers stay unchanged.

### Details

- The case that a missing Vector table raises is kept as the degraded-mode path, so FTS-only retrieval is asserted
  without an embedding.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `scripts/agent/memory/types.py` `MemoryHit` and `MemoryQuery` stay unchanged until the amem008 cutover, so any
  assertion that uses the legacy shape must be moved to the canonical hit shape in this row.

## Security considerations

- N/A: test fixtures only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The retrieval tests assert FTS-only, optional Vector, hybrid, hard filters, ranking, and the current-session
  exclusion on the canonical shape.

## Out of Scope

- The filter clause (`scripts/agent/memory/retriever.py`), the ranking factors (`scoring.py`), the merge (`rrf.py`), the
  query builder (`fts_query.py`), and the table names (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rebuild the fixtures on the canonical shape and replace the permissive-filter assertion | Pending | — | — | Names follow `UNK-05` |
| 2 | Add the exclusion, FTS-only, hybrid, and ranking cases | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-013` (test coverage of retrieval behavior)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/agent/memory/test_memory_retriever.py`
