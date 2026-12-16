## Goal

- Declare one module-level `_LEG_ERRORS: tuple[type[BaseException], ...]` in `scripts/rag/stages/search.py` holding the five types the two retrieval legs catch today, use it in both `except` clauses, and rewrite the two leg docstrings so their claim is bounded by the name (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope

**Release unit**: declared retrieval-leg catch set

## Assumptions

- Verified at HEAD 146f02001: `:8` and `:9` are `import sqlite3` and `import struct`; the vector leg `_vector_leg` starts at `:53`, its docstring at `:56` reads "Return (hits, failed) for the vector leg; never raises past its leg.", its `except (` at `:60` with members at `:61-65` (`sqlite3.OperationalError`, `RuntimeError`, `ValueError`, `OverflowError`, `struct.error`); the FTS leg `_fts_leg` starts at `:70`, its docstring at `:73` carries the same claim, its `except (` at `:77` with members at `:78-82` - the two tuples are byte-identical and entered together in commit `a4305748e`; the counter lines at `:118` (`vector_errors += int(vec_failed)`) and `:126` (`fts_errors += int(fts_failed)`); `get_status` at `:158-167` returns `FAILURE, "all search legs failed"` when every attempted leg failed, `DEGRADED, "search leg failure"` otherwise, and never `FALLBACK`; `rg -c "sqlite3.OperationalError"` and `rg -c "struct.error"` each report 2; file size 6882 B.
- The two tuples catch only what the probe recorded (`issues/20261214-204012_piprev012_leg-failure-taxonomy.md` `## Measured behavior (probe, reverted)`): an escaping `sqlite3.DatabaseError` (not `OperationalError`) and a `TypeError` from `scripts/rag/utils.py:157` leave `SearchStage.run` today, which is why the docstrings' unbounded claim is false at HEAD.
- `Gated`: `plans/done/20261215-120829_piprev011_false-lazy-import-claims.md` phase 2 - that Plan edits this file's import block and function-level comments (`:47` lazy `httpx` import, `:49-51` from-import comment, `:91` `cast(_httpx.AsyncClient, http)`), which moves every line number this document cites; no other closed Plan targets this file (the target tables of `piprev001` to `piprev010` were re-checked in the `piprev011` cycle and hold no row for it). Re-locate by the content anchors both Plans preserve: the two `except (` blocks, the two "Return (hits, failed)" leg docstrings, the counter lines, and `get_status`.

## Design decisions

- Keep the members exactly as they are - five types, current order, `OverflowError` included - so the commit is a pure naming extraction provable behavior-preserving by the AC-2 diff check (Plan REQ-003; `OverflowError` removal is a separate owner decision, `UNK-02`).
- Place the constant with the module's other module-level constants before the first `def`, so both nested legs close over it and `rg -n "^_LEG_ERRORS"` finds it as a module-level name (Plan REQ-001, AC-1).
- Land the extraction alone, with `git diff -- tests/` empty: the extraction commit is only reviewable against the recorded baseline counts that prove no test changed (Plan REQ-009 commit structure, `Release units` reason).

## Alternatives considered

- Option B - replace `sqlite3.OperationalError` with `sqlite3.DatabaseError` in the leg set and in `scripts/rag/stage_lifecycle.py:91-97`: rejected on three measured grounds - `issubclass(sqlite3.OperationalError, sqlite3.DatabaseError)` is `True`, so `scripts/rag/db_connection.py:65`'s pair is redundant rather than a family policy; `issubclass(sqlite3.InterfaceError, sqlite3.DatabaseError)` is `False`, so the escape the Issue names still holds; and the change converts a measured loud abort into silent degradation for an error class with no recorded occurrence (Plan Design decision 1).
- Option C - raise a named rag error from `RagRepository` and catch that: rejected because it rewrites the repository's raw-sqlite contract (`scripts/rag/repository.py:186`) and changes what the `RagLayerError`-only conversion at `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:202` observes (Plan Design decision 1, Scope Out-of-Scope).
- Document the boundary without naming it in code: rejected - the escape list must be statable in docs and tests, and a test that pins the membership (`test_leg_catch_set_is_one_declared_tuple` (new)) needs an importable name (Plan target-row Reason).

## Implementation

### Target file
`scripts/rag/stages/search.py`

### Procedure

1. Re-locate by content (after the closed `piprev011` Plan lands): the two `except (` blocks with their five-member tuples, the two "Return (hits, failed)" leg docstrings, the module-level constants region, the counter lines, and `get_status` (Plan Phase 1).
2. Declare `_LEG_ERRORS: tuple[type[BaseException], ...]` at module level with the five members `sqlite3.OperationalError`, `RuntimeError`, `ValueError`, `OverflowError`, `struct.error` in that order, before the first `def`, and replace both leg `except` tuples with `except _LEG_ERRORS as e:` (Plan Phase 2, REQ-001, REQ-002, REQ-003).
3. Rewrite the two leg docstrings: each states the leg degrades for `_LEG_ERRORS` (new) and that any other exception propagates out of `SearchStage.run`; no docstring in the file may claim unbounded catching (Plan Phase 2, REQ-004).
4. Run `uv run mypy scripts`, `uv run ruff check scripts/rag`, `uv run ruff format --check`, and `uv run pytest tests/rag -q`, and confirm `git diff -- tests/` is empty for this commit (Plan Phase 2, REQ-009 commit structure).

### Method

- One added module constant, two `except`-clause replacements, and two docstring rewrites; the tuples' five members move verbatim into the constant, so the diff contains no new or removed type name (AC-1, AC-2).

### Details

- The two warning log calls keep their exact format strings and arguments, both legs still return `([], True)` on a caught failure and `(hits, False)` otherwise, and the counter arithmetic at the two `+= int(...)` lines and the `SearchDiagnostics` fields are unchanged (Plan REQ-003).
- `get_status` is untouched: it already returns the statuses the rewritten docs pages will name (Plan AC-2, row evidence `:158-167`).
- The module already imports `sqlite3` and `struct`, so the constant adds no import (Plan row evidence `:8,9`).

## Compatibility considerations

- The extraction is behavior-preserving at the type level, so every existing test - including the 9 leg-injection sites in `tests/rag/test_rag_stages.py` and `tests/rag/test_stage_lifecycle.py`'s 42 tests - passes against either commit order (Plan Assumptions).
- `_LEG_ERRORS` (new) is module-private: `tools/check_compat_shims.py`'s removed-name patterns and `tools/generate_reference_table.py --check` are unaffected (Plan Predictable fallout check).

## Security considerations

- No catch-set change, so no exception is newly swallowed or newly surfaced; the change makes the existing swallow list nameable.

## Rollback considerations

- Reverting the commit restores the two inline tuples and the two old docstrings; nothing else in the file or the tree changes, and the follow-on test commit (seq 02) remains independently revertable (Plan REQ-009 commit structure).

## Validation plan

- `rg -n "^_LEG_ERRORS" scripts/rag/stages/search.py` returns one match before the first `def`; `rg -c "sqlite3.OperationalError" scripts/rag/stages/search.py` and `rg -c "struct.error" scripts/rag/stages/search.py` each report 1; `rg -c "_LEG_ERRORS" scripts/rag/stages/search.py` reports 3; the constant's members are the five types in the current order (AC-1).
- `git diff -- scripts/rag/stages/search.py` shows no change to the two `logger.warning` calls, the two `return [], True` statements, the counter lines, or `get_status`; both docstrings name `_LEG_ERRORS` (new) (AC-2).
- `git diff -- tests/` for this commit is empty; `uv run mypy scripts`, `uv run ruff check scripts/rag`, `uv run ruff format --check`, and `uv run pytest tests/rag -q` are green (Plan Phase 2, AC-1).

## Completion criteria

- The file contains one module-level `_LEG_ERRORS` (new) with the five members in their current order, both legs catch it, both leg docstrings bound their claim by the name, the rg counts are 1 / 1 / 3, the gate runs are green, and the commit touches no test file (REQ-001 to REQ-004; AC-1, AC-2).

## Out of Scope

- The four new tests (seq 02); the two documentation rewrites (seq 03, seq 04); removing `OverflowError` from the set (`UNK-02`); the lifecycle tuple in `scripts/rag/stage_lifecycle.py:91-97` and the redundant sqlite pairs (`UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the two `except (` blocks, the two leg docstrings, the constants region, the counter lines, and `get_status` by content (Plan Phase 2 setup) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 2 | Declare `_LEG_ERRORS` (new) with the five members in their current order and use it in both `except` clauses (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 3 | Rewrite the two leg docstrings to bound their claim by `_LEG_ERRORS` (new) (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |
| 4 | Run mypy, ruff, ruff format, and `tests/rag`, and confirm `git diff -- tests/` is empty for this commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev012 commits 41f0652cb 9a6075e11 75449514f 22d6b1fb5 |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/done/20261214-204012_piprev012_leg-failure-taxonomy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-125921_piprev012_leg-failure-taxonomy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-024429
- **Related target files**: `scripts/rag/stages/search.py`

## Execution Result (2026-12-16)
- Verification at HEAD 666289def (post-`piprev011`): the content anchors were re-located as the record directs - `_EMBED_CONCURRENCY = 8` at `:28` before the first `def` (`:31`), the vector leg docstring 'never raises past its leg' at `:56` with its `except (` tuple at `:60-65`, the FTS leg docstring at `:73` with its tuple at `:77-82`, the counter lines at `:118` and `:126`, and `get_status` returning `FAILURE, "all search legs failed"` / `DEGRADED, "search leg failure"`; `rg -c "sqlite3.OperationalError"` and `rg -c "struct.error"` each reported 2 at the baseline. The `piprev011` phase-2 edits had shifted every cited line number exactly as the `Gated` note predicted.
- Executed in Commit 1 (41f0652cb): `_LEG_ERRORS: tuple[type[BaseException], ...]` was declared at module level (`:30`, after `_EMBED_CONCURRENCY`, before the first `def`) with the five members `sqlite3.OperationalError`, `RuntimeError`, `ValueError`, `OverflowError`, `struct.error` in their current order, both leg tuples were replaced by `except _LEG_ERRORS as e:`, and the two leg docstrings were rewritten to state the bounded claim (degrades for `_LEG_ERRORS`; any other exception propagates out of `SearchStage.run`). The git diff contains only the constant block, the two `except`-clause replacements, and the two docstring lines - the members moved verbatim, no type name added or removed, and the two `logger.warning` calls, the two `return [], True` statements, the counter lines and `get_status` are untouched (AC-2).
- Gates at this commit: `uv run mypy scripts` clean on 512 source files; `uv run ruff check scripts/rag` and `uv run ruff format --check` clean; `check_docstrings.py` reported no new violations; `git diff -- tests/` was empty (REQ-009 commit structure); `uv run pytest tests/rag -q` passed 1089 (the recorded baseline with the `piprev011` seam test).
- Wording correction recorded: AC-1 says `rg -c "_LEG_ERRORS"` reports 3, but `rg -c` counts matching lines and AC-2 simultaneously requires the two docstrings to name `_LEG_ERRORS`, so the landed count is 5 (declaration + two `except` clauses + two docstring mentions). The three code sites AC-1 counts are all present.
