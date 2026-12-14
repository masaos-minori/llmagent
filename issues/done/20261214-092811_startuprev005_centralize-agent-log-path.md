# Centralize the /opt/llm/logs/agent.log path literal used by startup modules

## Priority
Low

## Summary
Introduce one shared constant for the production agent log path and use it in the six startup-path modules that currently repeat the `"/opt/llm/logs/agent.log"` string literal, so the path is defined in exactly one place outside `scripts/shared/logger.py`.

## Background
`scripts/shared/logger.py` already owns the path-relativization logic via `_PRODUCTION_LOG_PREFIX`, but each consumer module still passes its own copy of the literal when constructing `Logger(__name__, path)`. The startup-path modules that construct `Logger(__name__, "/opt/llm/logs/agent.log")` are: `startup.py`, `startup_mcp_starter.py`, `startup_component_init.py`, `startup_reporter.py` (module level), `startup_validation.py` (method-local, line 245), and `shared/retry_helper.py` (function-local, line 43) — plus runtime modules listed under Out of Scope.

## Problem
The literal appears 13 times in source (Explicit in code, Confidence: High): 12 times under `scripts/agent/` (startup path: `startup.py:39`, `startup_mcp_starter.py:41`, `startup_validation.py:245` method-local, `startup_component_init.py:27`, `startup_reporter.py:22`, `shared/retry_helper.py:43` function-local; runtime path listed under Out of Scope), plus one example line inside `scripts/shared/logger.py`'s docstring. Changing the production log location (e.g. moving logs under `LOG_DIR` for a deployment change) requires auditing every occurrence, and a missed copy silently writes to the old path.

## Reason for Change
A single constant removes the drift risk for the path this whole repo's operations documentation references, and the startup modules are the densest cluster of the literal.

## Implementation Intent
Define one exported constant in `scripts/shared/logger.py` (the module that already interprets the prefix), e.g. `AGENT_LOG_PATH = "/opt/llm/logs/agent.log"`, and replace each `Logger(__name__, "/opt/llm/logs/agent.log")` call in the six startup-path modules with `Logger(__name__, AGENT_LOG_PATH)`.

## Target Files or Areas
- `scripts/shared/logger.py` (new constant)
- `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_validation.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/startup_reporter.py`
- `scripts/agent/shared/retry_helper.py` (function-local construction at line 43)

## Required Changes
- Add `AGENT_LOG_PATH` to `scripts/shared/logger.py` and use it internally where the literal already appears in that module (its docstring example line).
- Replace the literal with the constant in the six `scripts/agent` modules listed above (construction sites only; keep each site's scope as-is).
- Keep every module's logger construction site (module level vs method-local) as-is; this issue changes only the path argument.

## Constraints
- `shared` is a leaf layer (import-linter `shared-is-leaf`): the constant lives in `shared.logger` and agent modules import it downward; no new agent -> shared-avoidance gymnastics.
- Constant value must equal the current literal exactly; `Logger`'s `LOG_DIR`-relativization behavior must not change.
- Do not rename or restructure logger instances in this issue (the startup-logger convention is `logger = Logger(__name__, ...)`).

## Acceptance Criteria
- `rg -F '"/opt/llm/logs/agent.log"' scripts/agent` reports zero matches for the six listed modules.
- The literal (or its defining constant) appears once in the repository source.
- All startup tests pass; log file routing is unchanged (same path resolution through `Logger`).

## Testing Expectations
- No new test behavior required; existing startup tests and any test asserting the log path (`rg "agent.log" tests`) pass.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on the edited files.

## Documentation Impact
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` and `rules/env.md` reference the production log path as an operational fact; verify the constant matches them. No doc content change expected.

## Out of Scope
- Runtime-path modules that repeat the literal but belong to the REPL/runtime review tasks: `scripts/agent/bg_task_monitor.py`, `scripts/agent/orchestrator.py`, and `scripts/agent/services/{mcp_health,routing_drift,workflow_schema,tool_validation}.py`. A follow-up may extend the constant to them.
- Changing the production log location itself.
- Converting any module from `shared.logger.Logger` to `logging.getLogger` or vice versa.

## Dependencies
- Land after `issues/20261214-092810_startuprev004_remove-dead-startup-validation.md` so `startup_validation.py` already has a single module-level construction to edit.

## Unresolved Questions
- Constant placement: `shared.logger` is the default here; confirm it is not better placed in a `constants`-style module (`Needs confirmation`, low impact).
- `shared/logger.py`'s docstring restricts `Logger` to "entry-point scripts only" and prescribes `logging.getLogger(__name__)` for library modules, yet twelve `scripts/agent` modules use `Logger` as their port (agent.log routing depends on it; the repository configures no root handler for plain `logging`). Whether the documented contract should be relaxed to cover agent modules logging to agent.log is a repo-wide decision outside this issue (`不明`).

## AI Implementation Instruction
Add the constant to `scripts/shared/logger.py`, import it in the five startup modules, and substitute only the path argument. Do not touch handler setup, levels, or redaction filters.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092811
- **Related target files**: `scripts/shared/logger.py`, `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_validation.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/shared/retry_helper.py`
