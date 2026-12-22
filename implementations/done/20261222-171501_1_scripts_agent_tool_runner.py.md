## Goal
Make declared order single-owner: delete the sort, the `call_order` map, and the returned lists from `_execute_with_dag`, `_run_plan_batches`, and `_run_group_calls` (all return `None`), name `complete_round` as the persisted-order owner in the docstring, trim the unused `typing.Any` import, and make the tests observe results through `collected` (REQ-001; REQ-003; REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 and UNK-02 proceed with the Plan's recommendations: delete the runner-side ordering assertions (the owning module already proves declared order), and convert both helpers to `None` returns.
- Adversarial correction recorded in the Plan (Step 3a): `call_order` (`scripts/agent/tool_runner.py:597`) is read only by the sort (`:599`), so it is deleted with it; the sort and return are at `:599` and `:614`.
- `_recorded_call` inserts every row it returns into `collected`, the success path and the captured-failure path alike (`scripts/agent/tool_runner.py:163-181`), so reading `collected` keeps each test's intent. `_recorded_call`'s return shape is unchanged.
- Overlaps with the mcpcallrev002/004/005 plans are judged compatible in the Plan: different functions, no shared symbol. If mcpcallrev004 lands first and edits the guard-trip breaks in the same two helpers, rebase onto its text rather than reverting it.

## Design decisions
- `_execute_with_dag` keeps every scheduling, logging, and stats side effect; only the ordering work and the returned value go. Its docstring gains one sentence: the persisted declared order is owned by `complete_round` (`agent.tool_round_completion`), which re-merges `collected` in declared order.
- A sequential group still ends early when `guard.scan_empty_result_repeat()` trips, and `_run_plan_batches` still dispatches no further batch afterwards.

## Alternatives considered
- Keep the returns so tests can read them: rejected (UNK-02), it leaves the same unused-value problem in the helpers.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
- `_run_group_calls` (`scripts/agent/tool_runner.py:190`): return `None`; the serialized branch awaits `_recorded_call` and breaks on the guard scan without appending; the gathered branch awaits `asyncio.gather(...)` without `list(...)`.
- `_run_plan_batches` (`:526`): return `None`; delete the `results` list and the `results.extend(...)` line; keep the `gather`, the logging, and the guard break.
- `_execute_with_dag` (`:563`): return `None`; delete the `call_order` map, `results = ...`, the `results.sort(...)` line, and `return results`; await `_run_plan_batches` without assignment; add the ownership sentence to the docstring.
- Change the three `-> list[Any]` annotations to `-> None`, then remove `Any` from `from typing import TYPE_CHECKING, Any` (`:17`) when `rg "\bAny\b"` shows no other use.

### Method
- Reader sites in `tests/agent/test_tool_runner.py` (21, re-counted at current source): `:337` `:443` `:491` `:519` `:1004` `:1204` `:2564` `:2589` `:2616` `:2635` `:2684` `:2780` `:2797` `:2811` `:2825` `:2904` `:2932` `:2952` `:3172` `:3188` `:3394`. Conversion rules: a call that passes `collected={}` first gets a local `collected: dict[str, tuple] = {}` and passes it; `len(results) == n` becomes `len(collected) == n`; `results[i][k]` becomes `collected[<call id>][k]` by id; `[r[0] for r in results] == [...]` becomes `sorted(collected) == sorted([...])`; the site at `:3394` passes `list(collected.values())` to `_collect_tool_result_msgs`.
- Remove the positional ordering assertions at the former `:524-525`, `:1009-1012`, and `:1210` (the `results[0][0]`/`results[1][0]` and `[r[0] for r in results]` order checks); an id-keyed lookup replaces them where the test also checks row content.
- Keep each test's intent (error-row markers, guard-trip counts, pairing); do not add an ordering assertion to this module (REQ-004).

### Details
- Run `rg "= await _execute_with_dag" tests` afterwards: it must report nothing.
- The prose reference to `_run_plan_batches` in a test comment (`tests/agent/test_tool_runner.py:1387`) stays valid.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: convert every `results = await _execute_with_dag(...)` reader site to a `collected` read and delete the positional ordering assertions, as listed in Method.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py -q`.

## Compatibility considerations
N/A: `_execute_with_dag` has no production reader (`scripts/agent/tool_runner.py:666` awaits it without assignment); the three helpers are private and no test calls the two helpers directly.

## Security considerations
N/A: no input, path, or trust boundary changes; dispatch, approval, and audit behavior are untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_round_completion.py -q`.
- `uv run ruff check scripts/agent/tool_runner.py tests/agent/test_tool_runner.py`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-scoped coverage `--fail-under=90` (the change is deletion-only on the `scripts/` side).

## Completion criteria
- No `return results`, no sort, no `call_order`, and no `list[Any]` remain in the three functions; the docstring names `complete_round` (AC-1); all 21 reader sites read `collected` and no assertion reads a returned list or the runner's order (AC-3); ruff and mypy are clean with the trimmed import (AC-5).

## Out of Scope
- `_merge_in_declared_order` and `complete_round`, DAG scheduling semantics, `_recorded_call`'s return shape, `execute_all_tool_calls`'s docstring, and any docs page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the sort, the `call_order` map, and the returned lists from `_execute_with_dag`, `_run_plan_batches`, and `_run_group_calls`; add the docstring ownership sentence; trim the `typing.Any` import | Completed | 20261222-201031 | 20261222-201031 | Files: scripts/agent/tool_runner.py, tests/agent/test_tool_runner.py |
| 2 | Convert the 21 return-value reader sites in `tests/agent/test_tool_runner.py` to `collected` reads and remove the runner-side ordering assertions | Completed | 20261222-201031 | 20261222-201031 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, lint-imports, fast gates, diff-cover | Completed | 20261222-201031 | 20261222-201031 | full suite + diff-cover pass; tool_runner/round_completion 140 passed; ruff, mypy, lint-imports, bandit, gates clean |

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
- **Requirement ID**: `REQ-001` (no ordering work, returns nothing), `REQ-003` (tests read `collected`), `REQ-005` (static checks clean)
- **Source issue**: issues/20261221-025651_mcpcallrev003_discarded-dag-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-111017_mcpcallrev003_discarded-dag-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171501
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`
