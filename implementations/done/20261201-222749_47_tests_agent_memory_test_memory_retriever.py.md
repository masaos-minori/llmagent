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
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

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
| 1 | Rebuild the fixtures on the canonical shape and replace the permissive-filter assertion | Completed | 20261202-182035 | 20261202-182035 | Files: tests/agent/memory/test_memory_retriever.py. Fixture DDL is the session DDL read from build_session_schema_sql with one plain stand-in per vec0 table, per the rule established by rows 30 and 41, so the names the fixture creates are the names the DDL declares and the FTS-only cases run without sqlite-vec. A case pins that the fixture's observed tables equal the DDL's declared names. No canonical name is hard-coded in the test file. Permissive assertion replaced by the hard-filter cases. Deviation: the removed pass-through case is replaced by a case asserting an empty caller value matches only empty rows, since the hard clause still defines behavior for an empty value. Deviation: the fixture default branch is empty so it matches the retriever's default caller value, and the insert helper writes a static statement instead of building column names from the defaults dict. |
| 2 | Add the exclusion, FTS-only, hybrid, and ranking cases | Completed | 20261202-182035 | 20261202-182035 | Added: current-session exclusion (excluded, no-session rows kept, nothing excluded without a session), FTS-only with no embedding, hybrid with a mocked KNN result, and ranking cases for relevance, recency, resolution state, recurrence, the recurrence cap, and unresolved-failure preference not applied to an unrelated query. Hit assertions moved to the canonical hit shape and read event_id. Kept: candidate-limit and query-builder assertions, the missing-Vector-table degraded path, the fixture factory and the retriever construction helpers. Deviation: the top_semantic and pinned-injection cases stay on the legacy entry table, since that path still reads the legacy shape until the amem008 cutover (row 21 decision), and its permissive branch boundary cases stay for the same reason. Deviation: scoring assertions compare against a base score constant because recurrence contributes 0.05 at the fixture defaults. Deviation: the query-intent case is named for the resolution state rather than a failure type, since the rule reads the state. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-182035 | 20261202-182035 | Targeted run: 78 passed (34 failed / 26 passed before the rewrite). Impact-selected run: 424 passed, 875 deselected. ruff format and check clean; bandit reports only the informational assert findings, and the two string-built insert findings are gone with the static statement. Gates clean. No coverage run: this row is not part of a release unit. |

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
