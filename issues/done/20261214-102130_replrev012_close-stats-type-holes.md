# Close the type holes in the `/stats` collector

## Priority
Low

## Summary
`scripts/agent/commands/cmd_config_stats.py` builds the `/stats` view model through three unchecked spots: a helper whose `getattr` result is returned as a generic type with no validation, a module-level function whose `ctx` parameter is implicitly `Any` and never read, and a `ctx.stats is not None` guard that contradicts the unconditional `ctx.stats.*` reads above it.

## Background
`scripts/agent/commands/cmd_config_stats.py` (6264 B; `_ConfigStatsMixin` is one of the `CommandRegistry` mixins) (Explicit in code, Confidence: High):

- `_safe` (lines 22-24):

```
def _safe[T](obj: object | None, attr: str, default: T) -> T:
    """Return getattr(obj, attr) if obj is not None, else default."""
    return getattr(obj, attr) if obj is not None else default
```

  used nine times in `_collect_stats` (lines 59-73), including int-typed fields (`llm_reconnects`, `llm_heartbeat_timeouts`, `llm_parse_errors`, `compress_count`, `fallback_truncate_count`, `memory_consistency_failures`, `memory_fts_fallback_count`) and one bool-typed field (`memory_circuit_open`, line 72).
- `_int_safe` (imported at line 19 from `agent.services.context_view`, used once at line 61 for `llm_partial_completions`) is the sibling helper in the same expression, and its body is deliberately stricter (Explicit in code):

```
def _int_safe(obj: object | None, attr: str, default: int = 0) -> int:
    """Return int(getattr(obj, attr)) if obj is not None, else default.

    Handles MagicMock and other non-numeric types gracefully.
    """
    if obj is None:
        return default
    val = getattr(obj, attr, None)
    if val is None:
        return default
    # Only accept actual int values; reject MagicMock, float, etc.
    if not isinstance(val, int):
        return default
    return val
```

  (`scripts/agent/services/context_view.py:24-38`, Confidence: High.)
- `_get_rag_db_configured(ctx)` (lines 27-37) has a return annotation (`-> bool`) but an unannotated `ctx` parameter, and its body never reads `ctx`: it lazily imports `db.config.build_db_config` and `shared.config_loader.ConfigLoader`, calls `_build_db_cfg(ConfigLoader().load("agent.toml"))`, and maps `ValueError`/`RuntimeError` to `False`. `ctx` is passed by the only call site (line 82).
  Because the function has one annotation, mypy treats it as typed and checks its body with `ctx` typed as implicit `Any` (`uv run mypy --no-namespace-packages scripts/agent/commands/cmd_config_stats.py` currently reports `Success: no issues found in 1 source file`) (Explicit in code, Confidence: High).
- `ctx.stats` is assigned unconditionally in the context constructor (`self.stats = RuntimeStats()`, `scripts/agent/context.py:421`) and is dereferenced unconditionally at `cmd_config_stats.py:56-58,61,71-73,74-75`, but guarded at lines 79-81 (`latency=LatencySnapshot(...) if ctx.stats is not None else None`).
- The `from typing import Any` import (line 15) exists only for the pass-through `__init__` (`*args: Any, **kwargs: Any`, lines 44-46), which is the constructor boilerplate handled by `issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`.
- Coverage: `_collect_stats` / `_cmd_stats` behavior is asserted by `tests/agent/commands/test_agent_cmd_config.py` (including the `rag_db_configured=True` hint path at lines 192-198, which patches `db.config.build_db_config`); no test calls `_safe` or `_get_rag_db_configured` directly (`rg "_get_rag_db_configured|_safe\(" tests` finds no direct call).

## Problem
- `_safe` returns `getattr(obj, attr)`, i.e. `Any`, as `T`, so the value's type is never checked against the dataclass field it fills (`StatsViewModel.llm_reconnects: int`, `memory_circuit_open: bool` in `scripts/agent/commands/models.py:31-47`). `_int_safe` was written with an explicit `isinstance` guard and a comment naming `MagicMock` and `float` as values to reject; `_safe` has none, so a non-numeric attribute value flows into an `int`-typed field and only surfaces later in formatting or comparison (`stats.llm_partial_completions > 0`-style checks) (Explicit in code, Confidence: High).
- The two helpers also differ in failure mode: `_int_safe` uses `getattr(obj, attr, None)` and falls back to the default when the attribute is missing, while `_safe` uses `getattr(obj, attr)` with no default, so a missing attribute raises `AttributeError` inside `/stats` instead of reporting the default (Explicit in code).
- One expression of "read a defensive stat from a possibly-None collaborator" is thus implemented twice, in one file, with two different strictness levels — the file imports the strict one and uses the lax one for 9 of 10 attribute reads (Explicit in code, Confidence: High).
- `_get_rag_db_configured(ctx)` advertises a dependency on the agent context that it does not have. The implicit `Any` parameter disables member checking, and the unused parameter is a signature a reader must keep passing for no reason (Explicit in code, Confidence: High).
- The `ctx.stats is not None` branch at lines 79-81 is unreachable against the production type (`ctx.stats` is always a `RuntimeStats`), while the lines above it already assume the same (Explicit in code, Confidence: Medium). Dead defensive code in the middle of a typed dataclass construction reads as a real None-case contract, and it is the kind of contradiction that later "fixes" propagate.

## Reason for Change
The file is the collector for `/stats`, the operator-facing session report. Keeping the read-side defensive helpers in one strict, annotated form removes the only place in the command layer where values enter a typed view model unchecked.

## Implementation Intent
- Delete `_safe` and route the nine reads through `context_view`'s existing helpers: `_int_safe` for the seven int fields, and either a sibling `_bool_safe(obj, attr, default)` added next to `_int_safe` in `scripts/agent/services/context_view.py` (mirroring the same `isinstance` rejection) or a direct `ctx.stats.stat_memory_circuit_open` read, since `ctx.stats` is never `None` (implementer records the choice).
- Annotate `_get_rag_db_configured` as `_get_rag_db_configured() -> bool` (drop the parameter) and drop the argument at the call site, or annotate it `_get_rag_db_configured(ctx: AgentContext) -> bool` under `TYPE_CHECKING` if the maintainer wants the signature to stay for a future config source — do not leave the implicit `Any`.
- Remove the `ctx.stats is not None` guard at lines 79-81 and construct `LatencySnapshot(data=ctx.stats.stat_latency)` unconditionally, matching the reads above it (keep the `latency: LatencySnapshot | None` field type in `models.py` unchanged).
- After the constructor change from `issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`, drop the now-unused `from typing import Any` import; if that issue has not landed, keep the import as is.

## Target Files or Areas
- `scripts/agent/commands/cmd_config_stats.py` (lines 15, 19-24, 27-37, 59-82)
- `scripts/agent/services/context_view.py` (only if `_bool_safe` is added next to `_int_safe`, lines 24-38)
- `tests/agent/commands/test_agent_cmd_config.py` (`/stats` assertions, lines 186-210 region)

## Required Changes
- No helper in `cmd_config_stats.py` returns `getattr`'s `Any` as a typed value.
- `rg "def _safe\[" scripts` matches nothing.
- `_get_rag_db_configured` has no unannotated parameter, and its signature matches what it actually reads.
- `/stats` output stays byte-identical for the current command surface.

## Constraints
- Behavior for MagicMock-based test contexts must not change in a way that hides failures: `_int_safe`'s MagicMock rejection is the intended semantics for test doubles, so switching the seven int fields to `_int_safe` is a tightening; verify `tests/agent/commands/test_agent_cmd_config.py`'s `/stats` assertions still see the values they assert today, and if a stub relied on `_safe` passing a mock through, fix the stub rather than the helper.
- `StatsViewModel` field names and types in `scripts/agent/commands/models.py` must not change: `_cmd_stats` (lines 85-140) and the `agent_07_*` docs read them by name.
- `_get_rag_db_configured`'s lazy `db.config` / `shared.config_loader` imports and its `except (ValueError, RuntimeError)` boundary must stay: the function is the Agent-side owner of `config/agent.toml` for this command (its comment at lines 31-32), and `tests/agent/commands/test_agent_cmd_config.py:192` patches `db.config.build_db_config` by that dotted path.
- Do not cache or move the `ConfigLoader().load("agent.toml")` call out of `_collect_stats` in this issue (a per-`/stats` config read is preserved behavior; see Unresolved Questions).
- `_int_safe`'s existing callers (`context_view.py:46,240-260`) must keep passing.

## Acceptance Criteria
- `rg "_safe\(" scripts/agent/commands/cmd_config_stats.py` shows only `context_view` helpers (`_int_safe` / the new bool helper), and `rg "def _safe\[T\]" scripts` matches nothing.
- `rg -n "def _get_rag_db_configured" scripts/agent/commands/cmd_config_stats.py` shows an annotation on every parameter it declares, and the function body reads only what the signature declares.
- `rg "ctx.stats is not None" scripts/agent/commands/cmd_config_stats.py` matches nothing.
- `uv run mypy --no-namespace-packages` passes on `scripts/agent/commands/`, and `rg "type: ignore" scripts/agent/commands` gains no new suppression.

## Testing Expectations
- No new production behavior is introduced, so the bar is preserving existing coverage: run `uv run pytest tests/agent/commands -q` before and after (node counts and outcomes unchanged), plus the `/stats` characterization assertions in `tests/agent/commands/test_agent_cmd_config.py`.
- If `_bool_safe` is added to `context_view.py`, add one small unit test for it next to the existing `_int_safe` tests in `tests/agent/services/` (rejecting a non-bool value, defaulting on `None`).
- `uv run ruff check` and `uv run mypy --no-namespace-packages`.

## Documentation Impact
`docs/23_agent/agent_07_08_`-region text that documents `/stats` output lines must still match the printed output (no change expected). Confirm no doc names `cmd_config_stats._safe` (`rg "_safe" docs` should stay free of that helper). Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, which currently lists the module-level helpers of this file.

## Out of Scope
- The pass-through `__init__` in this mixin (`issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`).
- Deleting `MaskedArgs` from `commands/models.py` (`issues/20261214-102121_replrev003_delete-dead-command-vocabulary.md`).
- Caching the `agent.toml` load, and moving `_get_rag_db_configured` into a service module.
- `_cmd_stats`' display formatting and the `Hint:` line wording.

## Dependencies
- Independent of the other REPL issues, except the shared `Any` import cleanup, which is only available after the mixin-constructor issue lands. Land either order; the later one rebases on this file.

## Unresolved Questions
- Whether the seven int reads should become plain typed attribute accesses (they are `ctx.stats` / `ctx.services_required.hist_mgr` fields that the production types guarantee) instead of going through `_int_safe`, i.e. whether the defensive helper is needed at all here (`不明`; the default here is to keep the helper call and only swap which helper is used).
- Whether `/stats` should keep re-reading `config/agent.toml` on every invocation or report the already-resolved RAG configuration from the container (`Needs confirmation`; behavior change, so it is excluded from this issue).

## AI Implementation Instruction
Type-and-helper consolidation only: reuse the existing strict helper rather than writing a third variant, and do not change any printed `/stats` line or any `StatsViewModel` field.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102130
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/services/context_view.py`, `tests/agent/commands/test_agent_cmd_config.py`
