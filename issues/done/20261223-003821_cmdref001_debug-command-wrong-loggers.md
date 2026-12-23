# Make /debug verbose and normal change loggers that exist

## Priority
Medium

## Summary
/debug verbose and /debug normal set the level of logger names that no module uses, so they change nothing but print that the level changed.

## Background
Agent modules create loggers with __name__ (for example agent.orchestrator). The logging-port decision in docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md (2026-12-21) says the agent process configures no root handler: Logger modules write agent.log, logging.getLogger modules have no handler and their records below WARNING are dropped.
Verification (2026-12-23, adversarial re-check): Corrected. The stale names are confirmed; renaming them alone cannot work.
- No logger is created as agent_repl or orchestrator.
- All logger.debug() calls in scripts/agent are in logging.getLogger modules. None of the Logger modules (including the orchestrator) has one, so raising the level of the Logger modules would still print nothing, and the earlier criterion about an orchestrator DEBUG record was vacuous.
- Those records need a handler. A handler on the "agent" package logger is not a root handler and takes no third-party records, so it stays inside the decision's constraints, but the decision text must then record the exception.
- Once any handler exists on the chain, the standard library lastResort handler stops printing WARNING records from those modules to stderr, so the handler set must keep a stderr WARNING output.
- plans/done/20261126-210258_cliplc009 treats /debug verbose as the accepted verbose boundary, so the command is meant to work.

## Problem
- Explicit in code: cmd_debug._DEBUG_LOGGER_NAMES is ('agent_repl', 'orchestrator').
- Explicit in code (rg over scripts/): no logger is created under either name, and neither is a parent of any agent.* logger.
- Explicit in code: tests/agent/commands/test_agent_rag.py asserts exactly these two names, so the tests pass while the command has no effect.

## Reason for Change
The command reports success while doing nothing, which misleads diagnosis.

## Implementation Intent
While verbose, attach to the "agent" package logger a redacting file handler for AGENT_LOG_PATH at DEBUG and a redacting stderr handler at WARNING, and set that logger to DEBUG; /debug normal removes both and resets the level. Provide the pair through a helper in shared/logger.py so the redacting formatter is reused. Repeating verbose must not add handlers twice.

## Target Files or Areas
- scripts/agent/commands/cmd_debug.py
- scripts/shared/logger.py
- tests/agent/commands/test_agent_rag.py
- tests/agent/commands/test_cmd_debug.py
- tests/shared/ (logger helper)
- docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md
- docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md

## Required Changes
- Remove _DEBUG_LOGGER_NAMES and add the attach/detach behavior above.
- Replace the name assertions with tests that use a real log file.
- Record the verbose-mode exception in the logging-port decision.

## Constraints
Do not enable DEBUG output that bypasses the redaction filter.

## Acceptance Criteria
- After /debug verbose a DEBUG record from agent.tool_runner reaches the agent log once; after /debug normal it does not.
- A registered secret in such a record is redacted.
- A WARNING from a logging.getLogger agent module appears on stderr in both modes.
- Third-party loggers gain no handler.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Required: the logging-port decision and the /debug rows.

## Out of Scope
The /debug toggle flag and Repository Context counts.

## Dependencies
N/A: none (issues/20261223-003107_sessref008_diagnostic-store-unwired-budget.md no longer edits cmd_debug).

## Unresolved Questions
Resolved (recommended option, proceed): verbose covers every agent.* logging.getLogger module, because that is where all DEBUG calls are. Not covered: shared.*, rag.* and third-party loggers. Rejected: a root handler (needs its own logging decision) and removing the subcommands (cliplc009 relies on them).

## AI Implementation Instruction
Verify with a real log record, not by asserting logger names.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003821
- **Related target files**: scripts/agent/commands/cmd_debug.py, scripts/shared/logger.py, docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md, tests/agent/commands/test_agent_rag.py, tests/agent/commands/test_cmd_debug.py, docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md
