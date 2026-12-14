# Move the session stat and correlation helpers out of the command mixin base

## Priority
Medium

## Summary
`reset_session_stats()` and `refresh_session_correlation()` live in `scripts/agent/commands/mixin_base.py`, but every production caller of both is in the services layer. Move them below the point where both layers can reach them, so `scripts/agent/services/` stops importing from `scripts/agent/commands/`.

## Background
`scripts/agent/commands/mixin_base.py` describes itself as the "Common type-annotation base for all CommandRegistry mixin classes"; the two functions are not mixin infrastructure. Their production callers are:
- `reset_session_stats()`: `scripts/agent/services/conversation_service.py` (`clear_conversation`) and `scripts/agent/services/session_transition.py` (`_commit`, `_commit_clear`).
- `refresh_session_correlation()`: `scripts/agent/services/session_transition.py` through its `_refresh_correlation()` wrapper, plus the inline copy in `scripts/agent/repl_input_loop.py` that `issues/20261214-102126_replrev008_dedup-session-correlation-refresh.md` proposes to route through the helper.
No command mixin calls either function; `_cmd_clear` and `_load_session`, named in `reset_session_stats()`'s docstring, now reach them through `clear_conversation()` and `SessionTransitionService.load()`.
`.importlinter` carries no contract for direction inside the `agent` package — its contracts are cross-layer (`shared` as a leaf, `rag` and `mcp_servers` not importing `agent`, `eventbus` isolation) — so the upward import is a convention violation, not a lint failure (Verified by reading `.importlinter`).
(Explicit in code, Confidence: High.)

## Problem
`scripts/agent/services/session_transition.py` and `scripts/agent/services/conversation_service.py` import from `scripts/agent/commands/`, while the command modules import services (`cmd_context.py` and `cmd_session.py` reach `SessionTransitionService` and `clear_conversation()` through lazy imports). The package-level dependency is bidirectional, and the only module that makes it bidirectional is this helper module. Two consequences:
- The command layer is the owner of behavior that belongs to session lifecycle state, so a change to session reset rules forces an edit in the CLI layer.
- The lazy-import comments in the command modules exist partly to keep that cycle from materializing at module import time, which makes the direction hard to see and easy to widen.

## Reason for Change
`SessionTransitionService` is now the single owner of session changes, and the helpers are its internal steps. Relocating them removes the only services-to-commands edge in the session path, which is also the cheapest step toward an enforceable intra-agent direction rule.

## Implementation Intent
Session-lifecycle state operations belong next to the state they mutate: `RuntimeStats` and the MCP tools handle are `AgentContext` fields, so the helpers belong in the context/state layer that both `commands` and `services` already import. The command layer keeps only presentation. Keep the helper signatures and behavior identical; this is a relocation, not a redesign.

## Target Files or Areas
- `scripts/agent/commands/mixin_base.py`
- `scripts/agent/services/session_transition.py`
- `scripts/agent/services/conversation_service.py`
- `scripts/agent/context.py` (candidate destination)
- `scripts/agent/repl_input_loop.py`
- `tests/agent/test_session_correlation_refresh.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`

## Required Changes
- Relocate `reset_session_stats()` and `refresh_session_correlation()` to a module below both layers (candidate: the context/state layer).
- Update the import sites in `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py` and, if `replrev008` has landed, `scripts/agent/repl_input_loop.py`.
- Leave `MixinBase` as annotation base and shared mixin helpers only.
- Update the `patch("...")` targets that patch these helpers by module path.
- Correct `reset_session_stats()`'s docstring caller list to name the services that actually call it.

## Constraints
- Both helpers are patched by module path in tests (`agent.services.session_transition.reset_session_stats` and the dedicated correlation tests); every patch target must move in the same change.
- `refresh_session_correlation()`'s no-op conditions (`tools is None`, `session_id is None`) are pinned by `tests/agent/test_session_correlation_refresh.py` and must not change.
- `MixinBase._out: OutputPort = CliOutputPort()` and the mixin base behavior belong to the output-port issues (`replrev001`, `replrev009`); do not touch them here.
- `agent.context` is already imported by both layers, which makes it a viable destination; verify the destination module introduces no new import cycle before moving.

## Acceptance Criteria
- `rg "from agent.commands.mixin_base import"` reports no hit from any `scripts/agent/services/` module.
- Both helpers have exactly one definition, in a module that is not part of the command mixins.
- `MixinBase` contains no session-lifecycle function.
- `lint-imports` and the session test suites pass unchanged in behavior.

## Testing Expectations
- Relocation is behavior-preserving: run `uv run pytest tests/agent/test_session_correlation_refresh.py tests/agent/services/test_session_transition.py tests/agent/services/test_conversation_service.py tests/agent/commands` before and after, expecting identical results.
- `PYTHONPATH=scripts uv run lint-imports` must stay green; add a candidate contract only as a separate decision (see Unresolved Questions).
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent` for the moved imports.

## Documentation Impact
Update required: the generated subpackage index lists `reset_session_stats` against `scripts/agent/commands/mixin_base.py`; regenerate it. State the ownership rule (session-lifecycle state operations live in the state layer, the command layer formats) in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`. If an intra-agent direction rule is decided, record it in `skills/DESIGN.md` and `rules/env.md` rather than in this issue's implementation.

## Out of Scope
- Changing what `reset_session_stats()` resets (owned by `issues/20261214-111831_sessrev007_reset-all-session-counters.md`).
- The inline correlation copy in `scripts/agent/repl_input_loop.py` (owned by `issues/20261214-102126_replrev008_dedup-session-correlation-refresh.md`).
- Adding a new `.importlinter` contract for intra-agent direction.

## Dependencies
- `issues/20261214-102126_replrev008_dedup-session-correlation-refresh.md` (open) — do this relocation after it, so its call site is already the shared helper and only one import site has to move.
- `issues/20261214-111831_sessrev007_reset-all-session-counters.md` depends on this relocation: change the location first, then the semantics.

## Unresolved Questions
- Needs confirmation: whether an intra-agent layer rule (commands over services over state) should be *enforced* by a new `.importlinter` contract, or kept as a documented convention. This issue relocates code and does not decide the contract.
- Needs confirmation: the destination module name. `agent.context` already owns `RuntimeStats`; a dedicated lifecycle module is an alternative. Confirm against `skills/DESIGN.md` module-boundary guidance.

## AI Implementation Instruction
Move the two functions and nothing else. Keep their bodies, signatures and docstring conditions identical except for the caller list. Update every import site and every test patch target in the same commit. Do not add an importlinter contract, do not touch `MixinBase`, and do not change reset semantics here.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111830
- **Related target files**: `scripts/agent/commands/mixin_base.py`, `scripts/agent/services/session_transition.py`, `scripts/agent/services/conversation_service.py`, `scripts/agent/context.py`, `scripts/agent/repl_input_loop.py`, `tests/agent/test_session_correlation_refresh.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/services/test_conversation_service.py`
