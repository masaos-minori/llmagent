# Extract config loading out of AgentContext.__init__ into an explicit load step

## Priority
Medium

## Summary
Move the configuration I/O currently executed inside `AgentContext.__init__` (`scripts/agent/context.py`: `ConfigLoader.restrict_to("agent.toml")` at line 424 and `build_agent_config()` at line 426 with its broad-except wrap) into an explicit classmethod (e.g. `AgentContext.create()`) or a separate load method, so constructing the context object no longer performs file I/O or global permission mutation by itself.

## Background
The unconditional `restrict_to("agent.toml")` in the constructor is an explicit requirement: `tests/agent/test_context.py` `Test...::test_restrict_to_called_unconditionally` (REQ-001) locks it, and `tests/agent/test_config_permission_cross_server.py` locks cross-server config access denial. Other process entry points (`rag/ingester.py`, `rag/crawler.py`, `rag/chunk_splitter.py`, `mcp_servers/server.py`) call `restrict_to()` for their own config file at their own entry.

## Problem
`AgentContext.__init__` (Explicit in code, Confidence: High):
1. mutates a process-global `ConfigLoader` restriction,
2. reads `agent.toml` from disk via `build_agent_config()`,
3. wraps any load failure in a broad `except Exception` (`noqa: BLE001`) into one `RuntimeError`.

Every test that needs a bare context pays for config file I/O and global state mutation, and a caller cannot construct a context with a pre-built `AgentConfig` (e.g. tests, the config-reload path) without going through the file. The fail-closed wrapping lives in a constructor where stage-specific startup handling would own it (Strongly implied by code).

## Reason for Change
Separating object construction from config acquisition makes the startup wiring testable, removes hidden global mutation from `__init__`, and gives the factory (or `repl.py`) an explicit place to load and validate config where startup severity is already handled.

## Implementation Intent
Keep `__init__` free of I/O: accept `cfg: AgentConfig` (and `db_config` through it as today) as a required constructor input. Add `AgentContext.create()` — or have `factory.build_agent_context`'s caller — perform the `restrict_to("agent.toml")` call, the `build_agent_config()` call, and the existing RuntimeError wrap, then pass the result into `__init__`. `AgentContext()` call sites in tests and production are updated to the new entry point.

## Target Files or Areas
- `scripts/agent/context.py` (`AgentContext.__init__`, new `create()` classmethod)
- `scripts/agent/factory.py` and `scripts/agent/repl.py` (whoever constructs the context — confirm the single production call site)
- `tests/agent/test_context.py`, `tests/agent/test_config_permission_cross_server.py`, and other tests constructing `AgentContext()`

## Required Changes
- Move `ConfigLoader.restrict_to("agent.toml")`, `build_agent_config()`, and the broad-except RuntimeError wrap into the explicit load step.
- Make `cfg` a required `__init__` parameter (typed `AgentConfig`).
- Update every production and test `AgentContext()` construction to the new entry point without changing construction order at startup.
- Preserve the fail-closed contract: a malformed `agent.toml` still raises `RuntimeError` naming the config dir and cause class.

## Constraints
- REQ-001 behavior must be preserved exactly: the restriction is applied unconditionally on every production construction path (`Needs confirmation` only for where it now lives, not whether it happens).
- Construction order at startup must not change: `factory.build_agent_context` still runs after the context exists, before MCP startup.
- `AgentSession(db_config=self.cfg.db)` timing inside construction may stay, as long as no new I/O is introduced.

## Acceptance Criteria
- `AgentContext.__init__` performs no config file read and no `ConfigLoader` mutation.
- All constructions that previously validated `agent.toml` at context creation still fail closed with the same `RuntimeError` shape.
- Existing REQ-001 and cross-server permission tests pass after being repointed to the new entry point (coverage preserved, not deleted).

## Testing Expectations
- Adjusted `tests/agent/test_context.py` (restrict_to assertion now targets `create()`), `tests/agent/test_config_permission_cross_server.py`.
- Regression test: constructing `AgentContext(cfg=...)` directly performs no disk read (assert via mock/`ConfigLoader` spy).
- Full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages`.

## Documentation Impact
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md` describes config loading ownership and the `restrict_to()` contract; update it to name the new entry point. Regenerate reference API docs per the docs gate.

## Out of Scope
- Changing which config file the agent is restricted to, or the cross-server permission model.
- Config reload semantics (`services/config_reload.py` already bypasses the constructor path via `build_agent_config(cfg_override=...)`).
- `session.py`'s fallback `build_agent_config()` when `diagnostics_cfg` is omitted (separate review area).

## Dependencies
- `issues/20261214-092814_startuprev008_tighten-factory-builder-helpers.md` touches the same construction wiring; land either first, but the second must rebase.

## Unresolved Questions
- Whether `restrict_to()` should remain tied to context creation (`create()`) or move to the process entry (`__main__.py` / `repl.py`) like the other processes do (`不明`; the REQ-001 test must keep passing under either choice).

## AI Implementation Instruction
Behavior-preserving extraction: same exception type and message shape, same stage order. Do not soften the broad except into selective catches unless the extracted step documents which error classes it expects.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092813
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/factory.py`, `scripts/agent/repl.py`, `tests/agent/test_context.py`, `tests/agent/test_config_permission_cross_server.py`
