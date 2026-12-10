## Goal

Read the whole repository and branch scope for the exact-hash duplicate lookup and drop the removed `memory_type` argument from the near-duplicate KNN call, so an identical event older than the 10 newest rows is detected instead of written as a new event (`REQ-001`, `REQ-004`; `AC-001`, `AC-004`).

## Scope
**Release unit**: N/A: not part of a release unit

One accessor call and its docstring in `_find_exact_hash_duplicate`, and one keyword in `_canonical_neighbor_ids`.

## Assumptions

- Verified 20261210: `_find_exact_hash_duplicate` (`scripts/agent/memory/ingestion.py:157-172`) iterates `self._store.search_events(repository=event.repository, branch=event.branch)` (lines 164-166) with no `limit` argument, so the candidate window is the accessor's default 10 rows, and the docstring at lines 160-161 states that window as the design.
- Verified `_canonical_neighbor_ids` passes `memory_type=None` at line 193 in a keyword call (`scripts/agent/memory/ingestion.py:191-197`); Plan row 11 removes the parameter, so this call site must change in the same run.
- `iter_events` is added by Plan row 10 (`scripts/agent/memory/store.py`), and its scope parameters are positional `repository` and `branch`, matching the values this method already passes.
- The exact-hash path is not embedding-dependent: it runs before `_fetch_embed_result_tracked` (`scripts/agent/memory/ingestion.py:132-136`), so a full-scope scan is the only way it can see an older identical event.

## Design decisions

- Use `iter_events` rather than raising `search_events`' limit here: `REQ-004` requires independence from a ranking limit, and a larger `limit` on the ranked accessor would still cap the scan and keep the false negative.
- Keep the hash comparison and the `event_id != event.event_id` guard unchanged: only the candidate source and the docstring wording move.
- Stop at the first match (existing `return candidate`): the generator makes the walk stop early, so the common hit case does not read the whole scope.

## Alternatives considered

- Compare a normalized-hash index in SQL instead of walking rows: rejected for this Plan, `_normalized_hash` is a Python function (`scripts/agent/memory/ingestion.py:41`) and no `content_hash` column exists in the canonical event table, so it would be a schema change outside the frozen scope.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
- Replace the loop source at lines 164-166 with `self._store.iter_events(event.repository, event.branch)`.
- Update the `_find_exact_hash_duplicate` docstring (lines 158-162): the candidate rows come from the batched store accessor, so the candidate window is the whole repository and branch scope rather than the accessor's default limit.
- Delete the `memory_type=None,` line from the `self._retriever.knn_search(...)` call (line 193), leaving `limit=5`, `branch=self._branch` and `repo=self._repo`.

### Method
- No change to `_persist_event_with_dedup` (lines 117-136), `_persist_event_with_embedding` (lines 137-155) or `_link_canonical_duplicates` (lines 204-221).

### Details
- The `for candidate in ...` shape is kept, so a generator and a list behave the same and the early `return` still short-circuits the walk.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: change the four `mock_store.search_events.return_value = ...` fixture lines (530, 549, 565, 591) to `mock_store.iter_events.return_value = ...`; add a false-negative case that returns 15 candidates whose 12th carries the normalized-identical content and asserts the event is treated as a duplicate (recurrence incremented, `save_event` not called); add a duplicate-hash case that asserts only the first matching candidate is returned and that the event's own `event_id` is never matched; update any `knn_search` assertion that names `memory_type`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py` passes; the false-negative case fails against the pre-change code because the default 10-row window hides the 12th candidate.

## Compatibility considerations

- The ingestion service now calls `iter_events` on the store object it is given, so a store double must expose it; the tests in this Plan run update the four fixture lines that pin `search_events`.
- Cost: a miss now scans the whole in-scope table in batches of 200 (Plan row 10) instead of reading 10 rows. The Plan's `Unknowns` records the full-scope iteration cost, and the 15-candidate case is the pinned regression that keeps it measured; the `tests/agent/memory` suite stays bounded by the in-memory fixtures.

## Security considerations

- N/A: no new SQL or I/O in this module; the reads move to the store accessor that owns them.

## Rollback considerations

- N/A: revert the commit together with Plan row 10 (the accessor this row calls) and Plan row 11 (the argument this row stops passing).

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_store.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.

## Completion criteria

- `rg -n "iter_events" scripts/agent/memory/ingestion.py` matches the dedup lookup, `rg -n "memory_type" scripts/agent/memory/ingestion.py` returns nothing, and the new dedup cases plus the retained ingestion tests pass.

## Out of Scope

- Adding `iter_events` (`scripts/agent/memory/store.py`, Plan row 10) and removing the parameter it calls (`scripts/agent/memory/retriever.py`, Plan row 11).
- Changing the near-duplicate threshold or the `-hit.score < threshold` comparison at lines 198-201.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-101726 | 20261210-101726 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261210-101726 | 20261210-101726 | companion test_memory_layer.py: 4 search_events fixture lines replaced with iter_events, false-negative 15-candidate case and first-match/self-skip case added; 38 tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-101726 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-101726 | 20261210-101726 | N/A: no documentation row cites this file |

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
- **Requirement ID**: `REQ-001` (remove the unused `memory_type` KNN argument), `REQ-004` (exact-hash dedup across the whole scope), `REQ-007` (regression tests)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`
