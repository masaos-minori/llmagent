# Resolve command handlers once in `CommandRegistry` and drop the `Callable[..., Any]` typing

## Priority
Medium

## Summary
`CommandRegistry` validates every handler in `__init__` and then looks the same handlers up again for every command in every dispatched line. Replace the per-line `getattr` lookup with a handler map built once during validation, type it as sync/async handler mappings instead of `Callable[..., Any]`, and fix the module docstring that omits the `/jobs` command group.

## Background
`scripts/agent/commands/registry.py` (193 lines) is the dispatch hub for the REPL's slash commands (Explicit in code, Confidence: High):
- `__init__` (lines 66-88): sets `self._ctx` / `self._out`, calls `super().__init__(ctx, out)`, then fail-fast validates all 15 `_COMMANDS` entries with `hasattr(self, _cmd.handler)` and `inspect.iscoroutinefunction(handler) != _cmd.is_async` checks.
- `_get_handler` (lines 86-93): `getattr(self, cmd.handler, None)`, annotated `-> Callable[..., Any]`, ends with `return handler  # type: ignore[no-any-return]`.
- `_invoke_handler` (lines 127-135) and `_run_matched_command` (lines 137-152) take `handler: Callable[..., Any]`.
- `dispatch()` (lines 172-193): for every input line, iterates all 15 `_COMMANDS` and calls `self._get_handler(cmd)` (line 184) *before* deciding whether the line matches the command name at all (lines 185-191).
- Module docstring (lines 10-16) lists the mixin groups: `cmd_session.py — _SessionMixin: /session commands`, and no `/jobs`; `/jobs` is a registered command (`command_defs_list.py:165-168`, handler `_cmd_jobs`, defined at `cmd_session.py:481`, and its own module docstring at `cmd_session.py:12` documents it).
- `tests/agent/commands/test_command_def_sync.py:126-141` call `registry._get_handler(reload_cmd)` and `registry._get_handler(mcp_cmd)` directly; the same file asserts `/help` output consistency at lines 77+ (`tests/agent/commands/test_command_defs.py:71,121` check `/help` command names).

## Problem
- Every dispatched line performs up to 15 `getattr` lookups plus 15 prefix/equality comparisons, and the handler lookup is repeated on every line even though `__init__` already proved each handler exists and matches its declared `is_async` (Explicit in code, Confidence: High). The validation pass and the lookup pass are two expressions of the same contract, with the lookup pass being the one that runs at runtime.
- `Callable[..., Any]` erases the handler contract across three functions and requires a `# type: ignore[no-any-return]` (line 93). Since `CommandDef.is_async` is already validated at construction, the real contract is two distinct shapes: sync handlers returning `None` and async handlers returning an awaitable — expressible without `Any` (Strongly implied by code).
- The docstring's mixin/command list is a documented inventory ("keep in sync with CommandRegistry base class list", line 10) that is out of sync: it omits `/jobs`, one of the 15 registered commands (Explicit in code).

## Reason for Change
This is the dispatch path of the interactive REPL: making the validated handler map the single runtime lookup point removes duplicated contract enforcement, and typing it removes the only `type: ignore` in the command package.

## Implementation Intent
- In `__init__`, while validating, build two mappings: `self._sync_handlers: dict[str, Callable[..., None]]` and `self._async_handlers: dict[str, Callable[..., Awaitable[None]]]`, keyed by `cmd.name`, populated from the same `getattr` the validation already performs.
- `dispatch()` matches the command name first (exact for non-prefix commands, boundary match for prefix commands), then fetches the handler from the appropriate mapping and calls `_run_matched_command`.
- Delete `_get_handler` (its contract is now the map), and annotate `_invoke_handler` / `_run_matched_command` with `Callable[..., None]` / `Callable[..., Awaitable[None]]` split by `cmd.is_async`, or a single `CommandHandler` alias pair declared next to `CommandDef` in `scripts/agent/commands/command_defs.py`.
- Update the module docstring's command inventory to name `/jobs` (and confirm the other five group lines are accurate).

## Target Files or Areas
- `scripts/agent/commands/registry.py` (lines 10-16, 66-93, 127-152, 172-193)
- `scripts/agent/commands/command_defs.py` (optional handler type aliases)
- `tests/agent/commands/test_command_def_sync.py:126-141` (repoint the two `_get_handler` tests to the new lookup)

## Required Changes
- Handler lookup happens once, in `__init__`; `dispatch()` uses the mapping.
- No `Callable[..., Any]` and no `type: ignore` remains in `registry.py`.
- The docstring inventory lists all registered command groups, including `/jobs`.
- The two tests that exercise `_get_handler` keep their intent (exact-match and prefix-command handlers resolve to the right bound method) against the new lookup.

## Constraints
- Order and identity of matching must not change: `dispatch()` currently returns on the first matching entry in `_COMMANDS` order (line 185 loop). A name-keyed mapping must reproduce the same winner when prefix commands overlap, so keep `_COMMANDS` order for matching and only use the map for handler retrieval.
- Prefix boundary matching (`line == cmd.name or line.startswith(cmd.name + " ")`, lines 186-187) and the `args = line[len(cmd.name):].strip()` slicing must stay identical.
- `_run_matched_command`'s documented blanket `except Exception` → `[error]`/`[usage]` rendering and `return True`, with `BaseException` propagating (lines 137-146), is a deliberate design and must not be altered.
- `dispatch()`'s `TypeError` for non-str input (lines 180-181) and `return False` fallback (line 193), consumed by `repl_input_loop.py:299-306` for the "Unknown command" echo, must stay.
- Fail-fast behavior for a `CommandDef` naming a missing handler or mismatching `is_async` must keep raising `AttributeError` / `TypeError` from `__init__`.

## Acceptance Criteria
- `rg "Callable\[\.\.\., Any\]|type: ignore" scripts/agent/commands/registry.py` matches nothing.
- `rg "_get_handler" scripts tests` matches nothing (map-based lookup replaces it).
- `rg "/jobs" scripts/agent/commands/registry.py` shows the docstring inventory entry.
- `uv run mypy --no-namespace-packages` passes on `scripts/agent/commands/` with one fewer suppression, and `rg "type: ignore" scripts/agent/commands` reports no new suppressions elsewhere.

## Testing Expectations
- Repointed `tests/agent/commands/test_command_def_sync.py` cases plus existing `tests/agent/commands/test_command_registry_dispatch.py`, `test_command_registry_consistency.py`, `test_removed_commands.py` pass unchanged in count and outcome.
- Add one regression test that a prefix command whose handler is missing raises `AttributeError` at construction (fail-fast contract), if not already covered.
- `uv run pytest tests/agent/commands -q`, full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages`.

## Documentation Impact
`docs/23_agent/agent_07_01_cli-and-commands.md` / `agent_07_03_cli-and-commands-command-registry.md` describe the dispatch flow and the mixin inventory; update only the passages that name `_get_handler` or the command-group list. Regenerate the reference API docs per the docs gate.

## Out of Scope
- The command-boundary error rendering semantics (`_emit_command_error`, lines 154-166).
- The hardcoded `/exit` help line (handled by `issues/20261214-102123_replrev005_single-source-reserved-commands.md`).
- The mixin constructor boilerplate (`issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`).

## Dependencies
- Shares `registry.py` with the mixin-constructor issue and the reserved-commands issue; land in any order, the later ones rebase.

## Unresolved Questions
- Whether the handler type aliases belong in `command_defs.py` (shared vocabulary) or stay private to `registry.py` (`Needs confirmation`, no behavioral impact).

## AI Implementation Instruction
Refactor lookup and typing only. Do not change matching precedence, error rendering, or the return-True contract, and do not add new `type: ignore` suppressions to satisfy mypy.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102124
- **Related target files**: `scripts/agent/commands/registry.py`, `scripts/agent/commands/command_defs.py`, `tests/agent/commands/test_command_def_sync.py`
