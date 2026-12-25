# Use `AGENT_LOG_PATH` in the four runtime modules that still spell the log path

## Priority
Low

## Summary
Replace the literal agent log path in the remaining `scripts/agent` modules with the existing constant.

## Background
`plans/done/20261214-174702_startuprev005_centralize-agent-log-path.md` added `AGENT_LOG_PATH` to `shared.logger`, converted the startup modules and left the runtime-path modules for a follow-up.

## Problem
`rg -n 'Logger\(__name__, "/opt/llm/logs/agent.log"' scripts/agent` still matches `orchestrator.py`, `bg_task_monitor.py`, `services/mcp_health.py` and `services/workflow_schema.py`.

## Reason for Change
Two spellings of one path in the same package invite a one-sided change.

## Implementation Intent
Import the constant and substitute only the path argument.

## Target Files or Areas
- `scripts/agent/orchestrator.py`
- `scripts/agent/bg_task_monitor.py`
- `scripts/agent/services/mcp_health.py`
- `scripts/agent/services/workflow_schema.py`

## Required Changes
- Pass `AGENT_LOG_PATH` in the four `Logger(...)` calls.

## Constraints
The resolved log path, logger names and construction scope do not change.

## Acceptance Criteria
- `rg -F '"/opt/llm/logs/agent.log"' scripts/agent` matches nothing.
- The test suite passes.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
None: no behavior change.

## Out of Scope
Literals under `scripts/rag`, other log files, and the docstring example in `shared/logger.py`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` before editing. Keep the diff to the listed files and their tests. Behavior-preserving: stop and report if a production caller or an observable difference appears.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210329
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/bg_task_monitor.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/services/workflow_schema.py`
