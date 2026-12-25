## Goal

- Satisfy REQ-009: replace the six trivial `is not None` assertions in
  `tests/rag/test_stage_lifecycle.py` with assertions on values the stage already
  records, and add `TwoStageFetchResult` to the module's `rag.models_data` import
  (`AC-3`, `AC-7`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- `run()` builds `fetch_result = TwoStageFetchResult(hits=ctx.reranked, ...)` and
  assigns `self.last_fetch_result = fetch_result` and
  `self.last_search_diagnostics = ctx.search_diagnostics`
  (`scripts/rag/stage_lifecycle.py:249-258`), so the isinstance checks and the identity
  hold even with `_run_stage` patched to return `None`.
- `SearchDiagnostics` is already imported at `:24`
  (`from rag.models_result import SearchDiagnostics`); only `TwoStageFetchResult` is
  added, to the `from rag.models_data import RagConfigImpl` line at `:23`.
- The Plan's probe verified each strengthened copy ran `46 passed` and each named
  mutation failed as expected.

## Design decisions

- Per def (line numbers from the Plan's citations):
  1. `test_query_propagated_to_context` (`:136`): from
     `mock_run_stage.call_args_list[0].args[1]` assert `ctx.query == "test query"`
     (the recorded `_run_stage` context argument; each call is `(stage, ctx, db)`).
  2. `test_history_context_propagated` (`:144`): same access, assert
     `ctx.history_context == "previous turn"`.
  3. `test_default_history_context_is_empty_string` (`:156`): assert
     `ctx.history_context == ""`.
  4. `test_last_fetch_result_set` (`:199`):
     `isinstance(lifecycle.last_fetch_result, TwoStageFetchResult)`.
  5. `test_last_search_diagnostics_set` (`:240`):
     `isinstance(lifecycle.last_search_diagnostics, SearchDiagnostics)`.
  6. `test_reranked_hits_in_fetch_result` (`:248`): capture `result` from `run()` and
     assert `lifecycle.last_fetch_result.hits is result.reranked` — identity, not
     equality; the neighbor `test_run_result_carries_the_fetch_result` pins the
     returned-result equality with `==`, this def pins the lifecycle-recorded identity.

## Alternatives considered

- Assert `is not None` on the context fields — rejected: the recorded values are
  exactly what the def names in its docstring; `is not None` cannot fail.
- Use `==` for def 6 — rejected: the identity `is` is the stronger contract and the
  probe confirmed it holds (`fetch_result.hits` and `result.reranked` are the same
  `ctx.reranked` object).

## Implementation

### Target file
`tests/rag/test_stage_lifecycle.py` (Modify)

### Procedure

1. Extend the import at `:23` to
   `from rag.models_data import RagConfigImpl, TwoStageFetchResult`.
2. Replace the six assertion lines listed in Design decisions; defs 1-3 read the
   context argument from `mock_run_stage.call_args_list`; defs 4-6 keep the existing
   `patch.object(lifecycle, "_run_stage")` fixture shape, with def 6 capturing the
   `run()` return value.

### Method

Test-side only; no production file is edited. The six defs keep their names, their
fixtures, and their `_run_stage` patch shape.

### Details

The six assertions are the module's six bare-`is not None` defs; together with the
three `test_config_reload.py` defs and the two MCP service defs they bring the
repo-wide bare-`is not None` count from 34 to 23 (`AC-3`).

## Compatibility considerations

- No symbol is removed or renamed; the consumer scan is not triggered.
- `tools/check_test_taxonomy.py` records module paths, not counts: unaffected.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/rag/test_stage_lifecycle.py` restores the module. The
strengthening lands in the Phase 4 commit, separate from the deletions (`AC-13`).

## Validation plan

- `uv run pytest tests/rag/test_stage_lifecycle.py -q` → 46 defs pass (46 collected at
  the plan-time HEAD); the six assertions fail under their named mutations.
- Mutation (`AC-7`, scratch copies inside the same directory): e.g. flip a recorded
  value (`"previous turn"` → `"x"`), the isinstance target, or the identity operand
  → each def fails; unlink every scratch copy after the run.
- `uv run ruff check tests/rag/test_stage_lifecycle.py` and
  `uv run ruff format --check tests/rag/test_stage_lifecycle.py` → clean.

## Completion criteria

- `AC-3`: the module's six bare-`is not None` defs are gone (6 of the 11 strengthenings
  that move the repo-wide count 34 → 23).
- `AC-7`: each of the six assertions fails under its named mutation.

## Out of Scope

- No other def in the module is touched (in particular the neighbor
  `test_run_result_carries_the_fetch_result` keeps its `==` shape).
- No production file is edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-150855 | 20261225-150911 | Files: tests/rag/test_stage_lifecycle.py REQ-009: six assertions strengthened; TwoStageFetchResult added to :23 import; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-150911 | 20261225-150911 | Module: 46 collected/46 passed; AC-7 scratch mutations (value flip, isinstance target, identity operand) each failed its def, scratch unlinked |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-009
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/rag/test_stage_lifecycle.py`
