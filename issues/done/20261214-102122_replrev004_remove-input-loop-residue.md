# Remove the dead `_REPL_RESERVED_COMMANDS` copy and the unused `loop` plumbing in `repl_input_loop.py`

## Priority
Low

## Summary
`scripts/agent/repl_input_loop.py` carries two pieces of dead code: a module-level `_REPL_RESERVED_COMMANDS` constant that the file never references (line 35), and an `asyncio.AbstractEventLoop` value that is fetched, threaded through `_read_input`, and never used (lines 208, 426, 434).

## Background
- `_REPL_RESERVED_COMMANDS = frozenset(["/exit"])` appears three times in the repository: `scripts/agent/repl.py:44` (live — returned by `reserved_repl_command_names()` at `repl.py:54-56` and consumed by `completion_command_names()` at `repl.py:59-61` and by `tests/agent/commands/test_command_registry_consistency.py:156-161`), `scripts/agent/repl_input_loop.py:35` (referenced nowhere in that file; the only occurrence of the name there is the definition itself), and `tools/check_docs_consistency.py:224` (its own copy for the docs gate).
- `_repl_loop` (line 419) does `loop = asyncio.get_running_loop()` at line 426 and passes it as `await self._read_input(loop)` at line 434. Inside `_read_input` (lines 208-266) the parameter is never read: the body uses `self._input.submit(request)`, `self._shutdown_event`, `asyncio.ensure_future`, and `asyncio.wait`, and the only `loop` occurrences in that region are prose in docstrings (Explicit in code, Confidence: High).
- Tests call the method positionally with a loop object at `tests/agent/test_repl.py:776,793,803,813,825,848,870,882`; the four `_read_input` patches at `tests/agent/test_repl.py:369,382,483,518` replace the method entirely and are unaffected.

## Problem
- The constant copy in `repl_input_loop.py` invites a reader to believe the input loop enforces the reserved-command boundary. It does not: the loop delegates slash handling to `CommandRegistry.dispatch()` (`repl_input_loop.py:299-306`) and exits via `_should_exit` (line 280). A future change to the reserved set made here would have no effect and would silently disagree with `repl.py` (Strongly implied by code).
- The `loop` parameter is a leftover of the earlier executor-based prompt read (the retired `run_in_executor` path that `tests/agent/test_repl.py:836-848` `test_read_input_never_calls_run_in_executor` locks as removed). Keeping it means the input loop still looks like it needs an event loop handle it does not use, and `get_running_loop()` at line 426 is a call made for no reason (Confidence: High).

## Reason for Change
Both are residue of past refactors in the REPL's hot loop; leaving them keeps misleading structure in the file that owns input handling.

## Implementation Intent
- Delete the `_REPL_RESERVED_COMMANDS` definition at `repl_input_loop.py:35`.
- Change `_read_input` to `async def _read_input(self) -> str | None:`, delete `loop = asyncio.get_running_loop()` at line 426, and call `await self._read_input()` at line 434.
- Update the eight test call sites in `tests/agent/test_repl.py` to the new signature.

## Target Files or Areas
- `scripts/agent/repl_input_loop.py` (lines 35, 208, 426, 434)
- `tests/agent/test_repl.py` (`_read_input` call sites in `TestReadInputShutdownRace` and `TestPromptReadDoesNotUseAnExecutor`)

## Required Changes
- Remove the unused constant; keep the `asyncio` import (it is used by `asyncio.wait`, `ensure_future`, and `Event`/`Task` annotations elsewhere in the file).
- Remove the parameter and the `get_running_loop()` call.
- Repoint the test calls; do not change what those tests assert (the SIGTERM race and the no-executor contract stay exactly as they are).

## Constraints
- The live reserved-command owner (`repl.py:44` via `reserved_repl_command_names()`) must stay untouched here; consolidation of the remaining copies is handled by `issues/20261214-102123_replrev005_single-source-reserved-commands.md`.
- `_read_input`'s shutdown race behavior (cancel `input_coro` on the shutdown-done branch, `repl_input_loop.py:225-235`) must not change: this is signature-only.
- `tests/agent/test_repl.py:1741` and `repl_input_loop.py:5,55` reference `_read_input` in docstrings/comments; update the wording only where the signature is quoted.

## Acceptance Criteria
- `rg "_REPL_RESERVED_COMMANDS" scripts/agent/repl_input_loop.py` matches nothing.
- `rg "_read_input\(" scripts/agent` shows only the argument-free call at line 434 and the definition.
- `rg "get_running_loop" scripts/agent/repl_input_loop.py` matches nothing.
- `tests/agent/test_repl.py` passes with the same number of test nodes as before.

## Testing Expectations
- Signature-only change: run `uv run pytest tests/agent/test_repl.py -q` before and after and compare node counts and outcomes.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on `scripts/agent/repl_input_loop.py`.

## Documentation Impact
None required. `docs/23_agent/agent_13_reference-api-generated.md` regenerates; the private method signature is not part of the documented contract.

## Out of Scope
- The `repl.py` / `tools/check_docs_consistency.py` copies of the reserved-command set (separate issue).
- `_repl_loop` control-flow structure and the shutdown-phase gates (`_accepts_work`, `_graceful_window`).

## Dependencies
- Land before or after `issues/20261214-102123_replrev005_single-source-reserved-commands.md` in either order; the second must rebase because both touch reserved-command handling.

## Unresolved Questions
- N/A: none.

## AI Implementation Instruction
Delete-only plus a signature change with test repointing. Do not refactor `_read_input`'s race logic while changing its signature.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102122
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`
