## Goal

Drop the removed `memory_type` argument from the vec0 KNN calls and pin the embedding dimension the KNN query path now enforces, so the real `sqlite-vec` cases stay executable after Plan rows 8 and 11 land (`REQ-001`, `REQ-005`; `AC-001`, `AC-005`).

## Scope
**Release unit**: config-key-removal

The unit label follows the Plan's `### Release units` declaration, which places Phase 5, the phase that cites this row, in `config-key-removal`; the change itself belongs to the embedding-validation and retrieval rows this test pins.

Four call sites, one deleted assertion pair, and the module's dimension fixture.

## Assumptions

- Verified 20261210: the KNN calls are `tests/agent/memory/test_memory_vec_session.py:101-102` (`knn_search([0.9, 0.9, 0.9, 0.9], None, 5, branch="main")`), `:112` (`nearest`), `:115` (`by_type`, the type-filter case), and `:118` (`by_branch`); the type-filter comment and assertion are lines 113-116.
- The module runs only when the extension exists (`pytestmark` skipif on `/opt/llm/sqlite-vec/vec0.so`, lines 28-31), so the cases exercise the real `vec0` virtual table built at line 79 by `build_session_schema_sql(_DIMS)`.
- `VectorRetriever.knn_search` packs the query through `_floats_to_blob(embedding)` with no dimension (`scripts/agent/memory/retriever.py:186`), and Plan row 8 makes that call enforce `db/store_protocols.py:get_embedding_dims()` (1024), the value the production session schema uses (`scripts/db/session_consistency.py:215`). The module's `_DIMS = 4` (line 26) is therefore no longer a valid dimension for its KNN calls.

## Design decisions

- Set `_DIMS = get_embedding_dims()` and build the seed and query vectors as `_DIMS`-long lists through one module-level `_vec(seed: float) -> list[float]` helper: it keeps the fixture's ordering intent (uniform vectors whose distances rank m3 nearest to m1, then m2) while matching the dimension the packed blob is required to have, and it mirrors the production schema instead of a 4-dimension stand-in.
- Delete the `by_type` case (lines 113-116) rather than keep an equivalent call with the remaining arguments: its whole point was that the type argument is accepted and unused, which is what `REQ-001` removes.

## Alternatives considered

- Keep `_DIMS = 4` and pass 4-dimension queries: rejected, `_floats_to_blob` would raise `ValueError` before `vec0` is consulted, because a `knn_search` call has no way to state a dimension the table does not carry.

## Implementation
### Target file
`tests/agent/memory/test_memory_vec_session.py`

### Procedure
- Change `_DIMS = 4` (line 26) to `_DIMS = get_embedding_dims()`, adding `from db.store_protocols import get_embedding_dims` to the import block (lines 18-22).
- Add `_vec(seed: float) -> list[float]` returning `[seed] * _DIMS` and replace the four-element vector literals (lines 57, 60, 63, 91, 98, 99, 101, 112, 115, 118, 135, 149) with `_vec(0.1)`, `_vec(0.9)`, `_vec(0.2)` and so on, keeping the intended nearest-neighbour order.
- Drop the `None` positional argument from the `knn_search` calls at lines 101-102, 112 and 118, leaving `knn_search(_vec(0.9), 5, branch="main")` and `knn_search(_vec(0.1), 5, branch="dev")`.
- Delete the type-filter case: the `by_type` call (line 115), its comment (line 113) and its assertion (line 116).

### Method
- The retained assertions stay as written: the event-id orderings and `hits[0].score == pytest.approx(0.0, abs=1e-5)` keep their meaning because the query and the stored blob are the same uniform vector in the exact-match case.

### Details
- The fixture builds the schema through `build_session_schema_sql(_DIMS)` (line 79), so the `vec0` column dimension and the packed blob length come from the same `_DIMS` value.

## Compatibility considerations

- This row must land together with Plan rows 8 and 11: before them the removed argument still exists, and after them a 4-dimension query blob raises in `_floats_to_blob`. The module skips when `vec0.so` is absent, so a host without the extension hides the failure; the CI host has it.

## Security considerations

N/A: test fixture change.

## Rollback considerations

N/A: revert the commit together with Plan rows 8 and 11.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_vec_session.py` on a host with `/opt/llm/sqlite-vec/vec0.so`.
- `uv run ruff format`, `uv run ruff check`.

## Completion criteria

- No `knn_search` call in the module passes a type value, no `by_type` case remains, and the vec-session cases pass with the configured dimension.

## Out of Scope

- The `memory_type` removal itself (`scripts/agent/memory/retriever.py`, Plan row 11) and the `memory_type` call update in `tests/agent/memory/test_memory_retriever.py` (Plan row 20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the KNN calls and the dimension fixture described in Implementation > Procedure | Completed | 20261210-101726 | 20261210-101726 | _DIMS=1024, _vec helper, 4 knn calls without the type argument, by_type case deleted; test_knn_widens_the_bound_to_fill_in_scope_hits added for the Plan row 11 scoping requirement (3b correction: the plain stand-in cannot run a vec0 scan) |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261210-101726 | 20261210-101726 | 8 vec-session tests pass on this host (vec0.so present); ruff clean |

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
- **Requirement ID**: `REQ-001` (remove the unused `memory_type` KNN argument, with all tests), `REQ-005` (KNN scoping on the real vec0 table), `REQ-002` (the dimension the KNN query blob must carry)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `tests/agent/memory/test_memory_vec_session.py`
