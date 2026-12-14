# Share the interruptible sleep helper

## Priority
Medium

## Summary
Three copies of the same eleven-line "sleep, racing against a shutdown event" helper exist in the agent: `agent/shared/retry_helper.py::_interruptible_sleep`, `agent/http_lifecycle_health_checker.py::_interruptible_poll_sleep`, and `McpServerStarter._interruptible_sleep()`. The bodies are identical apart from how the event is reached (parameter vs. `self._shutdown_event`) and from an inverted parameter order between the first two. Keep one helper in `agent/shared/retry_helper.py` and make the other two sites call it.

## Background
- `scripts/agent/shared/retry_helper.py:86-105`:
  ```
  async def _interruptible_sleep(
      shutdown_event: asyncio.Event | None, delay: float
  ) -> bool:
      """Sleep for `delay` seconds, racing against *shutdown_event*.

      Returns True iff the shutdown event fired before `delay` elapsed.
      """
      if shutdown_event is None:
          await asyncio.sleep(delay)
          return False
      sleep_task = asyncio.ensure_future(asyncio.sleep(delay))
      shutdown_task = asyncio.ensure_future(shutdown_event.wait())
      done, pending = await asyncio.wait(
          {sleep_task, shutdown_task}, return_when=asyncio.FIRST_COMPLETED
      )
      for task in pending:
          task.cancel()
      return shutdown_task in done
  ```
  Its own call site is `retry_helper.py:57` inside `retry_once_with_delay()` (`retry_helper.py:16-38`), which is the retry helper the MCP starter uses.
- `scripts/agent/http_lifecycle_health_checker.py:49-69` `async def _interruptible_poll_sleep(delay: float, shutdown_event: asyncio.Event | None) -> bool`: the same statements in the same order, with the parameters swapped and a longer docstring ("returns False if the full delay elapsed normally or no `shutdown_event` was configured"). Call site: `http_lifecycle_health_checker.py:223` inside the health-poll loop (`if await _interruptible_poll_sleep(poll_interval_sec, shutdown_event):`).
- `scripts/agent/startup_mcp_starter.py:258-273` `async def _interruptible_sleep(self, delay: float) -> bool` on `McpServerStarter` (class at line 44): the same statements, reading `self._shutdown_event` instead of a parameter. Call site: `startup_mcp_starter.py:83` (`if await self._interruptible_sleep(stagger_delay):`) in the staggered-server-start path.
- `scripts/agent/startup_mcp_starter.py:33` already imports `from agent.shared.retry_helper import retry_once_with_delay`, so the module that owns the canonical helper is already a dependency of the starter.
- Test coupling to the copy, not the original: `tests/agent/test_http_lifecycle_health_check.py:740` patches the module attribute (`patch.object(hc_module, "_interruptible_poll_sleep", _advance)`) to advance the poll clock. `tests/agent/test_startup_mcp_lifecycle.py:200` and `:509` name `McpServerStarter._interruptible_sleep` in their docstrings as the interruption path they exercise.
- `retry_helper.py` is 3675 B; `http_lifecycle_health_checker.py` 13744 B; `startup_mcp_starter.py` 11671 B - all well under the 32768 B module ceiling.
- `rg -n "return_when=asyncio.FIRST_COMPLETED" scripts` shows other race patterns (`agent/startup.py:119`, `agent/repl_input_loop.py:227,342`, `rag/ingestion/orchestrator.py:172`, `eventbus/subscribe_route.py:231`) that race a shutdown against something other than a sleep; those are not this helper and are out of scope.
(Explicit in code, Confidence: High.)

## Problem
The helper encodes one shutdown-semantics rule: cancel both racing tasks, report which one completed, and treat "no shutdown event" as a plain sleep. Three copies mean the rule can drift in the place a reader is least likely to look. It has already drifted in one visible way: `retry_helper._interruptible_sleep(shutdown_event, delay)` and `_interruptible_poll_sleep(delay, shutdown_event)` take the same two arguments in opposite orders, which is a live mis-call hazard for anyone moving a call between the two modules, and the keyword-free call style (`await _interruptible_poll_sleep(poll_interval_sec, shutdown_event)`) makes the swap silent.

There is also a behavioral asymmetry worth a decision rather than an accident: `retry_helper.py:53-56` checks `shutdown_event.is_set()` before calling `_interruptible_sleep()` and raises `StartupInterrupted`, while the other two sites rely on the helper's own race to notice an already-set event. Whether an already-set event must short-circuit before the sleep is therefore expressed twice in one path (retry helper) and once elsewhere, and a change to one copy changes shutdown latency for only some startup paths.

Finally, the copies hide the shutdown contract from review. `retry_helper.py` is documented as the shared retry helper for startup; the fact that its private sleep implementation is also the health-poll sleep and the stagger sleep is invisible, so a fix to task cancellation (for example using `asyncio.wait_for` or a timeout instead of two `ensure_future` tasks) has to be found and applied in three modules.

## Reason for Change
This is the batch's cleanest consolidation: the three bodies are identical, the canonical home already exists in the same package (`agent/shared/retry_helper.py`), and one of the two duplicate call sites already imports that module. It also reduces the surface of `startup_mcp_starter.py` and `http_lifecycle_health_checker.py`, the two files `mcprev004` edits for the capability resolver, so the two consolidations can land one after the other in the same area.

## Implementation Intent
One helper, three call sites:
- Keep `agent/shared/retry_helper.py`'s `_interruptible_sleep(shutdown_event, delay)` as the single implementation, and make it non-underscore-prefixed (e.g. `interruptible_sleep`) if it is imported across modules, since a leading underscore signals a module-private name that other modules are importing today.
- Delete `http_lifecycle_health_checker._interruptible_poll_sleep` and call the shared helper from `http_lifecycle_health_checker.py:223`.
- Delete `McpServerStarter._interruptible_sleep()` and call the shared helper with `self._shutdown_event` from `startup_mcp_starter.py:83`.
- Do not change the pre-sleep `shutdown_event.is_set()` short-circuit in `retry_once_with_delay()` in this change; whether the other two sites need the same short-circuit is a separate question recorded below.
- Keep the longer, more explicit docstring on the surviving helper so the removals do not lose the "no shutdown_event configured" clause.

## Target Files or Areas
- `scripts/agent/shared/retry_helper.py` (the surviving helper)
- `scripts/agent/http_lifecycle_health_checker.py` (`_interruptible_poll_sleep`, lines 49-69; call site line 223)
- `scripts/agent/startup_mcp_starter.py` (`_interruptible_sleep`, lines 258-273; call site line 83)
- `tests/agent/test_http_lifecycle_health_check.py` (patch point at line 740)
- `tests/agent/test_startup_mcp_lifecycle.py` (docstring references at lines 200, 509)

## Required Changes
- One surviving sleep helper; two deletions; three call sites updated.
- Update the health-check test patch so it patches the name the poll loop actually calls (either the shared module attribute imported into `http_lifecycle_health_checker`, or a module-level alias), keeping the test's ability to advance the clock without real time.
- Preserve the return semantics at both call sites: `True` means abort the loop or the staggered start.

## Constraints
- Direction: `agent/http_lifecycle_health_checker.py` and `agent/startup_mcp_starter.py` importing `agent/shared/retry_helper.py` is an intra-agent edge; `.importlinter` has no contract covering intra-`agent` sub-package direction (its 10 contracts are cross-package, `.importlinter:19-115`), so the change cannot break a contract, but `agent/shared/__init__.py`'s own rule that `agent/shared/` must not import from `agent/commands/`, `agent/services/`, `agent/memory/`, or `agent/repl/` must keep holding - the helper must not grow a dependency on those packages.
- `retry_helper.py` currently imports `agent.startup` lazily inside `retry_once_with_delay()` (`retry_helper.py:47,58`); the sleep helper itself must stay free of that import so callers that only need the sleep do not pull startup types.
- Do not rename the shared helper's parameter order without updating its own call site at `retry_helper.py:57`; the surviving order should be the existing `(shutdown_event, delay)` and the migrated call sites must use it deliberately (or use keyword arguments to make the order unambiguous).
- Keep cancellation behavior identical: both pending tasks are cancelled before returning. A refactor to `asyncio.wait_for` is only acceptable if a test proves the same abort-on-shutdown behavior and no leaked task.
- Shutdown timing must not change: no added `sleep`, no polling interval, no busy loop.
- `PYTHONPATH=scripts uv run lint-imports` must stay at 10 contracts kept / 0 broken.

## Acceptance Criteria
- `rg -n "return_when=asyncio.FIRST_COMPLETED" scripts/agent/http_lifecycle_health_checker.py scripts/agent/startup_mcp_starter.py` returns no match, and the pattern appears exactly once under `scripts/agent/` for the sleep race (`scripts/agent/shared/retry_helper.py`).
- `rg -n "def _interruptible_poll_sleep" scripts` returns no match; `rg -n "def _interruptible_sleep" scripts` returns at most the single shared definition.
- `uv run pytest tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py` passes, then `uv run pytest tests/agent` passes.
- `uv run python tools/check_module_size.py` stays ALL OK, and `uv run mypy scripts/agent` plus `uv run ruff check scripts/agent` are clean with no new suppression (`rules/coding.md:42`).

## Testing Expectations
- Run the shutdown-interruption tests first: `uv run pytest tests/agent/test_startup_mcp_lifecycle.py -k "interrupt or shutdown"`, then `uv run pytest tests/agent/test_http_lifecycle_health_check.py`.
- Behavior lock: a test that sets `shutdown_event` before the call and a test that sets it mid-delay, asserting both return `True` promptly (bounded by a timeout) and that no task remains pending. Add the mid-delay case for the stagger path if only the retry path has one today.
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
No document names these private helpers (`rg -n "_interruptible" docs` currently returns no match), so no prose change is expected. `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` describes the health poll loop's abort behavior in behavior terms; check it only if the shutdown semantics change. Private helpers are not manifest entries; verify with `uv run python tools/generate_reference_table.py --check`. Run the `rules/tool-gates.md` doc gates only for a document actually edited.

## Out of Scope
- The `_resolve_required_capability()` duplicate in the same two files (`issues/20261214-141004_mcprev004_share-capability-resolver.md`).
- `retry_once_with_delay()`'s retry semantics, exception rebuilding (`_rebuild_after_retry`), and secret masking.
- The other `asyncio.wait(FIRST_COMPLETED)` races in `startup.py`, `repl_input_loop.py`, `rag/ingestion/orchestrator.py`, and `eventbus/subscribe_route.py`, which race a different pair of futures.
- Whether the pre-sleep `shutdown_event.is_set()` short-circuit should apply at all three sites (recorded as an open question here, not resolved by this issue).

## Dependencies
- Sequence with `issues/20261214-141004_mcprev004_share-capability-resolver.md`: both edit `scripts/agent/startup_mcp_starter.py` and the health-checker side; land one at a time.
- Independent of the `mcp_status.py` items (`mcprev001`, `mcprev003`, `mcprev007`, `mcprev008`).
- No dependency on `issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md`, which covers duplication inside `startup_mcp_starter.py`; that issue must not introduce a second sleep helper with the same name.

## Unresolved Questions
- Needs confirmation: whether the health-poll and stagger paths intentionally omit the pre-sleep `shutdown_event.is_set()` check that `retry_once_with_delay()` performs. The code differs; no comment explains the difference (`不明`).
- Needs confirmation: whether the surviving helper should be public (`interruptible_sleep`) once three modules import it. Renaming it changes the module's private-name style, and `agent/shared/retry_helper.py`'s docstring presents the module as a shared helper for startup code (`不明` which naming the maintainer prefers).
- Needs confirmation: whether the test at `tests/agent/test_http_lifecycle_health_check.py:740` may patch the shared module instead of the health-checker module, or whether patching the importer's local name is the required pattern for this test suite (`不明`).

## AI Implementation Instruction
Delete `_interruptible_poll_sleep()` and `McpServerStarter._interruptible_sleep()`, migrate both call sites to `agent/shared/retry_helper.py`'s helper with the `(shutdown_event, delay)` order, and update the health-check test's patch point so it still advances the clock. Do not alter `retry_once_with_delay()`'s semantics.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141005
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_lifecycle.py`
