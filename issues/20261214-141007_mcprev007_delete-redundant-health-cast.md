# Delete the redundant health-state cast

## Priority
Low

## Summary
`_resolve_health_state()` ends with `return cast(McpServerHealthState, registry.get_state(key))`, but `registry` is typed `McpServerHealthRegistry | None` and `McpServerHealthRegistry.get_state()` already returns `McpServerHealthState`. The cast changes nothing, is not required by any mypy setting, and hides the fact that the value is already the right type. Delete it.

## Background
- `scripts/agent/services/mcp_status.py:67-72`:
  ```
  def _resolve_health_state(ctx: AgentContext, key: str) -> McpServerHealthState:
      """Get the health state for a server, falling back to UNAVAILABLE."""
      registry = ctx.services_required.health_registry
      if registry is None:
          return McpServerHealthState.UNAVAILABLE
      return cast(McpServerHealthState, registry.get_state(key))
  ```
  `rg -n "cast\(" scripts/agent/services/mcp_status.py` returns exactly this one match (line 72).
- The registry is concrete, not a protocol or `Any`: `scripts/agent/context.py:361` declares the `AppServices.__init__` parameter `health_registry: McpServerHealthRegistry | None = None`, and `context.py:387` assigns `self.health_registry = health_registry`. `AgentContext.services_required` is a property returning `AppServices` (`context.py:443`), so `ctx.services_required.health_registry` has type `McpServerHealthRegistry | None`, and the `if registry is None` branch above already narrows it.
- The method's declared return type: `scripts/shared/mcp_health.py:105` `def get_state(self, server_key: str) -> McpServerHealthState:` on `class McpServerHealthRegistry` (`mcp_health.py:49`), whose state store is `self._states: dict[str, McpServerHealthState]` (`mcp_health.py:59`).
- `mypy` is configured with `warn_return_any = true` and `warn_unused_ignores = true` but not `warn_redundant_casts` (`pyproject.toml:127-132`), so a redundant cast produces no diagnostic and survives review.
- `cast` is imported at `mcp_status.py:11` (`from typing import TYPE_CHECKING, Any, cast`) and used only at line 72, so removing the cast leaves an unused import that ruff reports as `F401`.
- The consumer reads the value as a string: `mcp_status.py:171` `health = _resolve_health_state(ctx, key).value.upper()`, so the enum type is only used for `.value`; nothing depends on the cast producing a narrower type.
(Explicit in code, Confidence: High.)

## Problem
A `cast` states "the static type here is not derivable, trust me". At this site the type is derivable in one step through two annotations the file already depends on. The cast therefore makes a checked value look unchecked, and it is the only cast in a 16133 B service module whose rest-of-file typing is otherwise accurate (`mcprev003` covers its one remaining `Any` parameter).

It also breaks if the underlying types change in the direction the cast pretends to protect against: if `get_state()` were changed to return a different shape (for example a `(state, reason)` tuple, which the neighboring health-interpretation code does elsewhere), the cast would keep `mcp_status.py` silent and the failure would appear at `.value.upper()` at runtime.

Because `warn_redundant_casts` is off, no tool removes such casts automatically, so each one needs a review decision. Recording this one keeps the count of suppressions and escape hatches in the MCP status path auditable, which is what `rules/coding.md:42` suppression governance is for.

## Reason for Change
This is the smallest item in the batch and the only pure-no-op edit: it removes an escape hatch from the same file that `mcprev001` shrinks, `mcprev003` types, and `mcprev008` re-contracts. Doing it alongside them keeps `mcp_status.py` free of type escape hatches rather than partially cleaned.

## Implementation Intent
Delete the cast and the import:
- Change line 72 to `return registry.get_state(key)`.
- Drop `cast` from the `typing` import at line 11, keeping `TYPE_CHECKING` and `Any` (the latter until `mcprev003` removes its use).
- Confirm mypy reports nothing new: the annotation chain (`context.py:361` -> `context.py:387` -> `mcp_health.py:105`) must already carry `McpServerHealthState` to the return statement.

## Target Files or Areas
- `scripts/agent/services/mcp_status.py` (`_resolve_health_state`, lines 67-72; import at line 11)

## Required Changes
- Remove the `cast(...)` call and the now-unused `cast` import.
- Keep the `McpServerHealthState.UNAVAILABLE` fallback for a missing registry, and keep the function's return annotation unchanged.

## Constraints
- No behavior change: `_resolve_health_state()` must keep returning the registry's state object unchanged, and `mcp_status.py:171`'s `.value.upper()` must produce the same string.
- Do not "fix" a mypy error by re-adding a cast or adding `# type: ignore`. If mypy reports an error after the deletion, that error is the finding: report what `get_state()` actually declares instead of papering over it (`rules/coding.md:42`).
- `shared/mcp_health.py` is a leaf module and `agent -> shared` is an existing edge (`mcp_status.py:15` already imports `McpServerHealthState` from it), so no import-layer change is needed; `PYTHONPATH=scripts uv run lint-imports` must stay at 10 contracts kept / 0 broken.
- Do not enable `warn_redundant_casts` as part of this change: that is a repository-wide mypy policy decision with a blast radius beyond this file, and it is out of scope here.
- `McpServerHealthRegistry.get_state()` itself must not be edited: it has other consumers (`shared/mcp_health.py` internal callers such as `record_failure()`, `mcp_health.py:68`).

## Acceptance Criteria
- `rg -n "cast\(" scripts/agent/services/mcp_status.py` returns no match, and `rg -n "^from typing import" scripts/agent/services/mcp_status.py` no longer imports `cast`.
- `uv run mypy scripts/agent/services` passes with no new suppression.
- `uv run ruff check scripts/agent/services` is clean (no `F401` for `cast`, none introduced for `Any`).
- `uv run pytest tests/agent/services -k "status or health"` passes, then `uv run pytest tests/agent` passes unchanged.

## Testing Expectations
- Run `uv run pytest tests/agent/services -k "mcp_status or health_state"` first, then `uv run pytest tests/agent/services`, then `uv run pytest tests/agent`.
- Typing proof: after the deletion, run `uv run mypy scripts/agent/services` and confirm no error at `mcp_status.py:72`; the absence of an error is itself the proof that the cast was redundant.
- `uv run ruff check scripts/agent/services`.

## Documentation Impact
No document names `_resolve_health_state` or claims a cast; `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents health states as values (`unavailable`, `half_open`, ...) rather than as Python types, so no prose change is expected. The function is private and not a manifest entry; verify with `uv run python tools/generate_reference_table.py --check`. Run the `rules/tool-gates.md` doc gates only for a document actually edited.

## Out of Scope
- Enabling `warn_redundant_casts` in `pyproject.toml`, and any repository-wide sweep for redundant casts.
- `McpServerHealthState`'s member set and the health-registry state machine (`shared/mcp_health.py`).
- The `cfg: Any` parameter in the same file (`issues/20261214-141003_mcprev003_type-status-probe-config.md`).
- The defensive `getattr(lifecycle, "get_process_snapshot", None)` in the same file (`issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md`).

## Dependencies
- Same-file sequence: land after `issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md` and together with `issues/20261214-141003_mcprev003_type-status-probe-config.md` and `issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md`; four issues edit `scripts/agent/services/mcp_status.py`, so land one at a time.
- No dependency on `shared/mcp_health.py` changes.

## Unresolved Questions
- Needs confirmation: whether the cast was added to satisfy an older mypy configuration (for example an earlier `disallow_untyped_*` setting) or to work around a now-removed indirection, for example a health-registry protocol that used to stand in for the concrete class. No comment in the file states a reason (`不明`).
- Needs confirmation: whether a `McpServerHealthRegistry` protocol exists anywhere that a test injects into `AppServices.health_registry`, which would make the cast load-bearing for that fake's looser typing. `rg -n "health_registry" tests` was not enumerated field by field in this review (`不明`).

## AI Implementation Instruction
Delete the cast, drop the unused import, and run mypy. If mypy reports anything at that line, stop and report what `McpServerHealthRegistry.get_state()` declares rather than restoring the cast.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141007
- **Related target files**: `scripts/agent/services/mcp_status.py`, `scripts/agent/context.py`, `scripts/shared/mcp_health.py`
