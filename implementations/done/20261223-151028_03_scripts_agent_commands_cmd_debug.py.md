## Goal
- Modify: replace `_DEBUG_LOGGER_NAMES` and `_set_log_level` with calls to the helper pair on `agent`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/commands/cmd_debug.py`.

## Assumptions
- Verbose covers every `agent.*` `getLogger` module (the Issue's resolved recommendation).
- Owner decision (logging-port exception). Options: (a) handlers on the `agent` package logger while verbose; (b) a root handler; (c) remove the subcommands; (d) convert modules to `Logger`. Chosen: (a). Reason: it is not a root handler, takes no third-party records, reuses the existing destination and redaction, whereas (b) and (d) need their own logging decision and (c) removes a command cliplc009 relies on. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not an individually given approval.
- DEBUG arguments of agent modules are redacted by value and Bearer rules only, as `Logger`-side records are; verbose is an explicit operator action.
- `Logger`-side `agent.*` loggers keep `propagate=False` and their own INFO level, so verbose neither duplicates nor adds their records.

## Design decisions
- Path B. Decision (alternatives in Assumptions): `enable_debug_handlers(name, log_file)` records the previous level in a module registry and returns without change when the name is already registered; `disable_debug_handlers(name)` removes and closes the registered handlers, restores the level, and is a no-op when not registered. An `OSError` on the file handler logs through `_fallback_logger` and still attaches the stderr handler. Once a handler exists on the chain the `lastResort` handler is silent, hence the WARNING stderr handler. `cmd_debug` keeps the printed `Log level:` messages and Repository Context block. Architecture: `agent` to `shared` is an allowed direction; no new import edge. Consumer scan: `_DEBUG_LOGGER_NAMES` and `_set_log_level` are used only in `cmd_debug.py` and its tests; the new functions are additive. Operational: no port, DB or MCP change. Fallout check: `logger.py` stays far below 32768 B; no inventory or pinned count changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/cmd_debug.py`
### Procedure
- Replace the name list with the helper calls in `scripts/agent/commands/cmd_debug.py` (REQ-002)
- Hand off the deploy of `scripts/shared/logger.py` and `scripts/agent/commands/cmd_debug.py` to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-002)
### Method
- The configured names match no logger.
### Details
- The configured names match no logger.
- `REQ-002`: `/debug verbose` enables the pair on the `agent` logger with `AGENT_LOG_PATH`; `/debug normal` disables it; `_DEBUG_LOGGER_NAMES` is removed.

### Companion test files
- `tests/agent/commands/test_agent_rag.py`
  - Procedure: Modify: replace the logger-name assertions with real-log-file tests of verbose and normal.
  - Validation: `uv run pytest tests/agent/commands/test_agent_rag.py` passes.
- `tests/agent/commands/test_cmd_debug.py`
  - Procedure: Modify: replace the `logging.getLogger` patches with patches of the helper pair.
  - Validation: `uv run pytest tests/agent/commands/test_cmd_debug.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_agent_rag.py tests/shared/test_logger.py -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`
- `rg -n '_DEBUG_LOGGER_NAMES|agent_repl' scripts/agent/commands tests/agent/commands`

## Completion criteria
- `AC-1` (REQ-001, REQ-002): After `/debug verbose` (also run twice), one DEBUG record from the `agent.tool_runner` logger appears exactly once in the agent log; after `/debug normal` a further record does not.
- `AC-4` (REQ-002): `rg -n '_DEBUG_LOGGER_NAMES|agent_repl' scripts/agent/commands tests/agent/commands` returns nothing and the updated tests pass.

## Out of Scope
- The `/debug` toggle flag, Repository Context counts, a root handler, DEBUG output of `shared.*`, `rag.*` and third-party loggers, converting modules to `Logger`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152755 | 20261223-152755 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-152755 | 20261223-152755 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-152755 | 20261223-152755 | Implemented; validation gates and tests passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003821_cmdref001_debug-command-wrong-loggers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021348_cmdref001_debug-command-wrong-loggers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151028
- **Related target files**: `scripts/agent/commands/cmd_debug.py`, `tests/agent/commands/test_agent_rag.py`, `tests/agent/commands/test_cmd_debug.py`
