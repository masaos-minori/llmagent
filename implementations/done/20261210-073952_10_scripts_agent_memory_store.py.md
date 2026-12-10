## Goal

Add a batched `iter_events` (new) accessor that walks the whole repository and branch scope, so exact-hash duplicate detection is no longer confined to the 10 newest rows `search_events` returns (`REQ-004`; `AC-004`).

## Scope
**Release unit**: N/A: not part of a release unit

One new generator method on `MemoryStore` and the class docstring's responsibility list.

## Assumptions

- Verified 20261210: `search_events` (`scripts/agent/memory/store.py:60-102`) ends with `ORDER BY event_time DESC LIMIT ?` and `limit: int = 10` (line 67), so a caller that does not pass a limit reads 10 rows only; `_EVENT_COLUMNS` (line 20) already selects `event_id` and `event_time`, which is what a keyset cursor needs.
- The store opens its own connection per accessor through `SQLiteHelper("session", db_config=self._db_config).open(row_factory=True)` (lines 98-100), which is the shape a batched accessor keeps.
- The Plan requires independence from a ranking limit, not the removal of `search_events`; `search_events` keeps its callers (`scripts/agent/memory/ingestion.py:164` moves to the new accessor, the retrieval and retention paths keep using it).

## Design decisions

- Keyset pagination on `(event_time, event_id)` descending rather than `LIMIT/OFFSET`: an offset scan re-reads earlier batches and shifts when events are inserted during the walk, while a cursor comparison (`event_time < ?` or equal time with a smaller `event_id`) stays stable and keeps each batch a bounded index read.
- Generator, not a list: the caller stops at the first hash match, so returning a lazily consumed iterator avoids materializing the whole scope. `search_events` stays the bounded, ranked-shape accessor.
- `batch_size` defaults to 200 and is keyword-only, matching the other Memory batch key (`memory_episodic_retention_batch_size`) rather than inventing a second default.

## Alternatives considered

- Give `search_events` a `limit=None` meaning "all rows": rejected, the row's responsibility is a separate batched accessor, and an unbounded limit on the ranked accessor would silently invite a full-table read in the retrieval path.

## Implementation
### Target file
`scripts/agent/memory/store.py`

### Procedure
- Add `from collections.abc import Iterator` to the import block (lines 13-19).
- Insert `iter_events` (new) after `search_events` (after line 102):

  ```python
  def iter_events(
      self,
      repository: str | None = None,
      branch: str | None = None,
      *,
      batch_size: int = 200,
  ) -> Iterator[EpisodicEvent]:
  ```

  - Build `where_clauses`/`params` from the same hard `repository = ?` and `branch = ?` filters `search_events` uses, and add the cursor clause after the first batch: `AND (event_time < ? OR (event_time = ? AND event_id < ?))`.
  - Run `SELECT {_EVENT_COLUMNS} FROM episodic_events {where} ORDER BY event_time DESC, event_id DESC LIMIT ?` with the cursor and batch values as `?` parameters, keeping the `# nosec B608` comment form the module already uses for its f-string SQL.
  - Yield `row_to_event(dict(row))` for each row of each batch; fetch the next batch only after the current one is consumed; stop when a batch returns fewer rows than `batch_size`.
  - Update the docstring to state that the accessor covers the whole scope, is independent of a ranking limit, and orders rows so the cursor is stable under concurrent inserts.
- Add `iter_events()` to the `Responsibilities:` list in the module docstring (lines 9-10) and to the class docstring shape (line 25) if the wording enumerates accessors.

### Method
- `search_events` (lines 60-102) and `get_event` (lines 48-58) are not modified.

### Details
- The cursor pair is taken from the last yielded row of the batch (`event_time`, `event_id`), so a batch boundary never skips or repeats a row even when `event_time` values collide.
- Each batch opens and closes its own `SQLiteHelper` context, the same lifecycle the retained accessors use.

### Companion test files
- `tests/agent/memory/test_memory_store.py`
  - Procedure: using the existing `store` fixture (lines 132-137, which patches `agent.memory.store.SQLiteHelper` to a fake over an in-memory connection), insert 25 canonical rows directly into `episodic_events`; add a batch-boundary test asserting `list(store.iter_events(repository="repo-a", branch="main", batch_size=10))` returns every in-scope row exactly once, including rows older than the 10 newest that `search_events` would return; add a scope-isolation test asserting rows with a different `repository` or `branch` are never yielded; add a duplicate-cursor test where several rows share the same `event_time`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_store.py` passes; the batch-boundary test fails against a `search_events`-based walk that stops at 10 rows.

## Compatibility considerations

- Additive public accessor: no existing signature changes. `tools/generate_reference_table.py --check` reports drift until Plan rows 23 and 24 regenerate `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, so this row and Phase 6 land in the same Plan run.
- Cost: a full-scope walk reads every in-scope event, so the caller that needs it is the exact-hash lookup (Plan row 12); the bounded ranked paths stay on `search_events`.

## Security considerations

- SQL is built from literal clauses with `?` parameters only, the same rule the module already documents with `# nosec B608`; `bandit` keeps its current finding set.

## Rollback considerations

- N/A: revert the commit together with its companion test row and the regenerated manifest rows.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_store.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.
- `uv run python tools/generate_reference_table.py --check` after Phase 6 regeneration.

## Completion criteria

- `store.iter_events(...)` yields every in-scope row exactly once across batch boundaries in the tests, `search_events` behavior is unchanged, and the memory store tests pass.

## Out of Scope

- Switching `_find_exact_hash_duplicate` to this accessor (`scripts/agent/memory/ingestion.py`, Plan row 12) and the `tests/agent/memory/test_memory_layer.py` dedup tests (Plan row 22).
- Changing `search_events`, its default limit, or its ordering.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-100619 | 20261210-100619 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261210-100619 | 20261210-100619 | companion test_memory_store.py TestIterEvents added: batch-boundary, scope-isolation, duplicate-cursor cases; 9 tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-100619 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-100619 | 20261210-100619 | N/A: manifest and generated reference are Plan rows 23, 24 |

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
- **Requirement ID**: `REQ-004` (whole-scope exact-hash lookup through a batched store accessor), `REQ-007` (regression tests)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/store.py`, `tests/agent/memory/test_memory_store.py`
