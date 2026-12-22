## Goal
Carry the turn boundary through `execute_all_tool_calls` to `complete_round` (`REQ-002`: explicit parameter); this file was missing from the earlier Plan.

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Step 3a finding: `complete_round` is reached only through `execute_all_tool_calls` (`:605`) and its inner `finish` (`:638-646`); its sole caller is `scripts/agent/llm_turn_runner.py:166`, changed in `seq` 07.
- Overlap (Plan Assumptions): the open mcpcallrev004 edits the reason argument of the same `finish()` call; the later change re-reads it.
- The empty-batch path `ctx.session.save_many([])` (`:633`) ignores the new return value and is left as is.

## Design decisions
- Add a required keyword-only `boundary: TurnPersistence` after `guard`, and pass `boundary=boundary` in the `complete_round(...)` call inside `finish`.
- The module is 28129 B against the 32768 B gate; the change adds a few dozen bytes.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
- Change the signature of `execute_all_tool_calls` to `(ctx, tool_calls, turn, out_failed_keys=None, *, guard, boundary)`.
- Pass `boundary=boundary` to `complete_round` in `finish`; add the `TYPE_CHECKING` import and one docstring sentence naming the parameter.

### Method
- Edit `scripts/agent/tool_runner.py:605-612` and `:638-646`.

### Details
- Do not change `_execute_with_dag`, `_emit_tool_result`, or the recorder writes (other open Plans).

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: Remove the field assignments (11 references) and pass `boundary=` to every `execute_all_tool_calls` call.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py -q`.
- `tests/agent/test_tool_loop_guard_wiring.py`
  - Procedure: Remove the field assignment and pass `boundary=` to `execute_all_tool_calls`.
  - Validation: `uv run pytest tests/agent/test_tool_loop_guard_wiring.py -q`.
- `tests/integration/test_rag_turn_integration.py`
  - Procedure: Replace the fixture assignments (`:149` `:196` `:201`) by passing the boundary as `boundary=`.
  - Validation: `uv run pytest tests/integration/test_rag_turn_integration.py -q`.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_loop_guard_wiring.py tests/integration/test_rag_turn_integration.py -q` after `seq` 07 lands.
- `uv run python tools/check_module_size.py`, mypy, ruff, fast gates.

## Completion criteria
- `execute_all_tool_calls` requires `boundary` and forwards it; the three companion suites pass.

## Out of Scope
- The `finish()` reason change (mcpcallrev004), DAG return-value removal (mcpcallrev003), recorder offload (flowrev001).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `boundary` parameter and forward it to `complete_round` | Pending | — | — | |
| 2 | Update the three companion tests | Pending | — | — | |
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
- **Requirement ID**: `REQ-002` (explicit parameter), `REQ-006` (companion suites)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/integration/test_rag_turn_integration.py`
