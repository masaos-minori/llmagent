# Route the startup session-correlation refresh through the shared helper

## Priority
Low

## Summary
`scripts/agent/repl_input_loop.py:122-126` re-implements, inline, the exact condition and effect of `refresh_session_correlation()` (`scripts/agent/commands/mixin_base.py:30-39`). Call the helper from the startup path and make the helper's docstring describe the real boundary, so the MCP transport correlation rule has one owner.

## Background
`scripts/agent/commands/mixin_base.py:30-39` (Explicit in code, Confidence: High):

```
def refresh_session_correlation(ctx: AgentContext) -> None:
    """Refresh the MCP transport correlation id after a session-id change.

    MUST be called by every flow that changes the active session id outside the
    one-time startup wiring in repl_input_loop (session restore, new-session
    clear). No-op when MCP tools are disabled (tools is None) or the session id
    is not yet assigned.
    """
    if ctx.services_required.tools is not None and ctx.session.session_id is not None:
        ctx.services_required.tools.set_session_id(str(ctx.session.session_id))
```

- Its only production caller is `scripts/agent/services/session_transition.py:83`, and its behavior is pinned by `tests/agent/test_session_correlation_refresh.py` (lines 34-46, 60, 86, 108) which assert both the call and the two no-op conditions.
- `scripts/agent/repl_input_loop.py:122-126` writes the same three lines inline, immediately after `ctx.session.start()` succeeds inside `run()`:

```
            if (
                ctx.services_required.tools is not None
                and ctx.session.session_id is not None
            ):
                ctx.services_required.tools.set_session_id(str(ctx.session.session_id))
```

- `tests/agent/test_session_restore.py:188` asserts `set_session_id` is *not* called on a restore path where the id is unassigned, which is the helper's `session_id is not None` condition expressed from the other side.

## Problem
One rule — "the MCP transport correlation id follows the active session id, when tools exist and an id is assigned" — is expressed twice with identical text (Explicit in code, Confidence: High). The docstring's carve-out ("outside the one-time startup wiring in repl_input_loop") is a boundary that a reader must remember rather than a distinction the code enforces, and the inline copy is the version that runs on every REPL start. A change to the correlation rule (for example a different id encoding than `str(...)`, which the `str()` call hints at: `ctx.session.session_id` is already an id value) must be found in both places, and the startup copy has no test of its own — coverage goes through `test_repl.py` wiring tests rather than the dedicated correlation tests (Strongly implied by code).

## Reason for Change
The helper exists precisely to keep this rule in one place, including the fail-closed `tools is None` handling. Using it in the startup path makes the dedicated correlation tests (`tests/agent/test_session_correlation_refresh.py`) cover every path that sets the correlation id.

## Implementation Intent
- In `scripts/agent/repl_input_loop.py`, replace lines 122-126 with a single `refresh_session_correlation(ctx)` call, importing it from `agent.commands.mixin_base` at module level (or under `TYPE_CHECKING` plus a local import if the import layer forbids it — verify against the `.importlinter` contract in `rules/env.md` before choosing).
- Update `mixin_base.refresh_session_correlation`'s docstring so it states that the startup path calls it too, and keep the "MUST be called by every flow that changes the active session id" requirement.

## Target Files or Areas
- `scripts/agent/repl_input_loop.py` (lines 122-126, imports at lines 20-33)
- `scripts/agent/commands/mixin_base.py` (docstring at lines 30-38)
- `tests/agent/test_repl.py` (wiring assertions that observe `set_session_id` during startup, if any)

## Required Changes
- One call replaces the inline condition.
- The helper's docstring no longer carves out the startup path.
- No change to when the call happens: still exactly once, after `ctx.session.start()` succeeds and before `await self._repl_loop()`.

## Constraints
- Import direction: `agent.repl_input_loop` is in the REPL runtime layer and `agent.commands.mixin_base` is in the command layer. Confirm the layer contract (`rules/env.md` six-layer model and `.importlinter`) permits the import; if it does not, the shared helper must move to a layer both may import (for example `agent.services.session_transition`, which already imports it from the other direction today) and that relocation is the fix — record the decision rather than bypassing the contract.
- Behavior must stay identical, including the no-op when `tools is None` (fail-closed, tested by `tests/agent/test_session_correlation_refresh.py:40,46,60`) and when `session_id is None`.
- The existing `run()` error handling around `ctx.session.start()` (`SchemaMissingError`, `RuntimeError`, `sqlite3.Error` branches at `repl_input_loop.py:110-121`) must keep reporting exactly once; the correlation call stays after the successful start.

## Acceptance Criteria
- `rg -n "set_session_id" scripts/agent` shows the call only inside `mixin_base.refresh_session_correlation` (plus the transport implementation it delegates to).
- `rg -n "refresh_session_correlation" scripts/agent` shows callers in `repl_input_loop.py` and `services/session_transition.py`.
- Startup still pins the correlation id: an existing or new `tests/agent/test_repl.py` (or `tests/agent/test_session_correlation_refresh.py`) assertion shows `set_session_id(<startup session id>)` on the startup path.

## Testing Expectations
- Add one startup-path assertion (patch `ctx.services_required.tools` and assert `set_session_id` was called once with the started session id) so the startup copy is covered by the correlation test file.
- Existing `tests/agent/test_session_correlation_refresh.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/test_session_restore.py`, and `tests/agent/test_repl.py` pass unchanged.
- `uv run import-linter` (the contract check named in `rules/toolchain.md`) must pass after the import is added.

## Documentation Impact
`docs/23_agent/agent_08_02_` session/correlation documentation: verify no passage describes the startup path as an intentional exception after the change. No hand-written doc quotes the inline snippet.

## Out of Scope
- `services/session_transition.py`'s transition ordering.
- The HTTP transport's own session pinning (`tests/shared/test_http_transport.py:400` covers `transport.set_session_id`).
- Changing the id encoding (`str(...)`).

## Dependencies
- Independent. If the helper must relocate to satisfy the import contract, that move touches `scripts/agent/services/session_transition.py` and `scripts/agent/commands/mixin_base.py` only.

## Unresolved Questions
- Whether `agent.repl_input_loop` importing `agent.commands.mixin_base` is permitted by the import-layer contract (`不明` until the `.importlinter` check is run; the issue states the alternative relocation if not).

## AI Implementation Instruction
Replace the inline condition with the helper call, then run the import-contract check. Do not copy the condition a third time, and do not move the call site relative to `ctx.session.start()`.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102126
- **Related target files**: `scripts/agent/repl_input_loop.py`, `scripts/agent/commands/mixin_base.py`, `scripts/agent/services/session_transition.py`, `tests/agent/test_session_correlation_refresh.py`
