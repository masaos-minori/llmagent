# Remove the pass-through `__init__` boilerplate from the command mixins

## Priority
Low

## Summary
Delete the seven pure pass-through `__init__` methods in `scripts/agent/commands/` and the no-op `MixinBase.__init__`, and stop forwarding `(ctx, out)` through the mixin chain in `CommandRegistry.__init__`. The chain exists only to hand two arguments to a `pass` body.

## Background
`CommandRegistry` (Explicit in code, Confidence: High):
- `scripts/agent/commands/registry.py:66-70` sets `self._ctx` and `self._out`, then calls `super().__init__(ctx, out)`.
- Each mixin forwards unchanged: `_ConfigMixin.__init__` (`cmd_config.py:73-75`), `_ConfigDisplayMixin.__init__` (`cmd_config_display.py:36-38`), `_ConfigStatsMixin.__init__` (`cmd_config_stats.py:44-46`), `_ContextMixin.__init__` (`cmd_context.py:47-49`), `_DebugMixin.__init__` (`cmd_debug.py:24-26`), `_McpMixin.__init__` (`cmd_mcp.py:221-223`), `_ToolingMixin.__init__` (`cmd_tooling.py:21-23`). Each body is `super().__init__(*args, **kwargs)` and nothing else.
- The chain terminates at `MixinBase.__init__(self, *args: Any, **kwargs: Any)` (`mixin_base.py:53-55`), whose body is `pass`.
- `_SessionMixin.__init__` (`cmd_session.py:57-61`) is the only mixin initializer with real work: it constructs `SessionTitleGen(self._ctx, self._out)` and `DbSessionOps(self._ctx, self._out)` after forwarding.
- `MixinBase` also carries the class-level annotations `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()` (`mixin_base.py:50-51`) that every mixin relies on; `TokenDisplay` (`token_display.py:26`) annotates only `_out`.

## Problem
- Six of the eight initializers add no behavior; they exist to satisfy a cooperative `super()` chain that discards its arguments (Explicit in code, Confidence: High).
- Every one of them is annotated `(self, *args: Any, **kwargs: Any)`, which erases the constructor contract for the whole command package: `CommandRegistry(ctx, out)` arguments are checked nowhere in the chain.
- In six of the seven files `Any` is imported only for this signature (`cmd_config.py`, `cmd_config_display.py`, `cmd_config_stats.py`, `cmd_context.py`, `cmd_debug.py`, `cmd_tooling.py` each contain exactly two `Any` occurrences: the import and the `__init__`), so the boilerplate also keeps six unused typing imports alive. `cmd_mcp.py` has a third `Any` use (`_format_tool_diagnostic_rows`) and must keep its import.

## Reason for Change
This is the same wrapper-removal class of cleanup already applied to `StartupOrchestrator` (`issues/20261214-092808_startuprev002_remove-startup-wrapper-methods.md`): boilerplate in the REPL's command layer misleads readers into believing constructor arguments are validated or consumed per mixin.

## Implementation Intent
- Delete the seven pass-through `__init__` methods and `MixinBase.__init__`.
- Keep `MixinBase`'s class-level `_ctx` / `_out` declarations (they are the type contract the mixins depend on).
- In `CommandRegistry.__init__`, keep the assignment order (`self._ctx`, then `self._out`, then the `super()` call) and change the call to `super().__init__()` with no arguments so that `_SessionMixin.__init__` still runs and constructs its two collaborators.
- Change `_SessionMixin.__init__` to `def __init__(self) -> None:` keeping the `SessionTitleGen` / `DbSessionOps` construction; whether it still calls `super().__init__()` (no arguments) or relies on the default object initialization is the implementer's choice, but it must no longer accept or forward `*args: Any`.
- Remove the now-unused `Any` imports from the six files where the `__init__` was the only use.

## Target Files or Areas
- `scripts/agent/commands/registry.py` (`__init__`)
- `scripts/agent/commands/mixin_base.py` (`MixinBase.__init__`)
- `scripts/agent/commands/cmd_config.py`, `cmd_config_display.py`, `cmd_config_stats.py`, `cmd_context.py`, `cmd_debug.py`, `cmd_mcp.py`, `cmd_tooling.py` (delete `__init__`, adjust `Any` imports)
- `scripts/agent/commands/cmd_session.py` (`_SessionMixin.__init__` signature only)

## Required Changes
- Delete seven mixin `__init__` methods and the no-op `MixinBase.__init__`.
- `CommandRegistry.__init__` calls `super().__init__()` with no arguments, after `self._ctx` / `self._out` are set.
- `_SessionMixin.__init__` no longer takes or forwards `*args: Any`; component construction stays exactly as today.
- Unused `Any` imports removed from the six files listed above.

## Constraints
- Assignment order in `CommandRegistry.__init__` must not change: `_SessionMixin.__init__` reads `self._ctx` and `self._out`, which today are set before the `super()` call (Explicit in code). If the `super()` call is dropped entirely, `_SessionMixin.__init__` must instead be invoked by an explicit step, and startup behavior must remain identical.
- `tests/agent/test_history_compression_consistency.py:382` instantiates `_ContextMixin()` directly with no arguments; that must keep working (a mixin without an `__init__` accepts no arguments, so this call remains valid).
- `MixinBase._ctx` / `_out` annotations, including the `CliOutputPort()` default, must remain so the mixins stay type-checkable.
- Fail-fast handler validation in `CommandRegistry.__init__` (the `_COMMANDS` loop) is unrelated to this change and must stay.

## Acceptance Criteria
- `rg "super\(\).__init__\(\*args" scripts/agent/commands` matches nothing.
- `rg "def __init__" scripts/agent/commands` reports only `CommandRegistry.__init__`, `_SessionMixin.__init__`, and the collaborator classes (`db_session_ops.DbSessionOps`, `session_title.SessionTitleGen`, models/DTO constructors).
- `uv run mypy --no-namespace-packages` passes on the whole `scripts/agent/commands` package, and no `Any` import remains in the six files where it was only used by the deleted signature.
- `uv run ruff check` reports no unused imports in the edited files.

## Testing Expectations
- No new test behavior required; existing `tests/agent/commands/` suite (19 files, notably `test_command_registry_consistency.py`, `test_command_def_sync.py`, `test_removed_commands.py`) and `tests/agent/test_history_compression_consistency.py` pass unchanged.
- Full suite plus `uv run ruff check` and `uv run mypy --no-namespace-packages`.

## Documentation Impact
Verify no document quotes the mixin `__init__` boilerplate. `docs/23_agent/agent_13_reference-api-generated.md` is regenerated by the docs gate; no manual doc edit expected.

## Out of Scope
- `MixinBase.refresh_session_correlation` and its duplicated call sites (separate issue).
- The `Callable[..., Any]` handler typing in `registry.py` (separate issue).
- `TokenDisplay`'s `_out` annotation style.

## Dependencies
- None. Independent of the other REPL-review issues; shares only `registry.py` text with `issues/20261214-102124_replrev006_fix-registry-dispatch-lookup.md`, so whichever lands second rebases.

## Unresolved Questions
- Whether `_SessionMixin.__init__` should keep an explicit no-argument `super().__init__()` call after the chain is emptied (implementer's judgment; both forms preserve behavior).

## AI Implementation Instruction
Delete-and-annotate change only. Do not introduce a new base-class helper or an `__init_subclass__` hook. If mypy reports a mixin that needs its own initialization beyond `_SessionMixin`, stop and report rather than re-adding a pass-through.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102119
- **Related target files**: `scripts/agent/commands/registry.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/commands/cmd_config.py`, `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_debug.py`, `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/commands/cmd_tooling.py`, `scripts/agent/commands/cmd_session.py`
