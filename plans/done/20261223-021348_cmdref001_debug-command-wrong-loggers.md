## Goal
- `/debug verbose` makes DEBUG records of the `agent.*` standard-library modules reach `agent.log`, redacted, and `/debug normal` undoes it.

## Priority
Medium

## Scope
- **In-Scope**: Verbose handlers on the `agent` package logger, a helper pair in `shared/logger.py`, the two `/debug` tests files, the logger tests, the logging-port decision text and the `/debug` rows.
- **Out-of-Scope**: The `/debug` toggle flag, Repository Context counts, a root handler, DEBUG output of `shared.*`, `rag.*` and third-party loggers, converting modules to `Logger`.
- **Dependencies**: N/A: none. The sessref008 diagnostic-store work no longer edits `cmd_debug.py`.

## Background
- Agent library modules use `logging.getLogger(__name__)` and the agent process configures no root handler (logging-port decision, 2026-12-21).
- Records of those modules below WARNING are therefore dropped.

## Problem
- `cmd_debug._DEBUG_LOGGER_NAMES` is `('agent_repl', 'orchestrator')`; no logger has either name or is their child under `agent.*`.
- `test_agent_rag.py` asserts exactly these names, so tests pass while the command does nothing.
- Every `logger.debug()` call in `scripts/agent` is in a `getLogger` module, so changing only levels would still print nothing.

## Reason for Change
The command reports success while doing nothing, which misleads diagnosis.

## Implementation Intent
While verbose, attach a redacting file handler (`AGENT_LOG_PATH`, DEBUG) and a redacting stderr handler (WARNING) to the `agent` logger and set it to DEBUG; `/debug normal` removes them and restores the level. The helper lives in `shared/logger.py`.

## Requirements
- `REQ-001`: `shared/logger.py` provides an idempotent enable and disable pair that attaches and removes, on a named logger, a redacting DEBUG file handler and a redacting WARNING stderr handler, and restores the previous level.
- `REQ-002`: `/debug verbose` enables the pair on the `agent` logger with `AGENT_LOG_PATH`; `/debug normal` disables it; `_DEBUG_LOGGER_NAMES` is removed.
- `REQ-003`: A WARNING from a `getLogger` agent module reaches stderr in both modes, and third-party loggers and the root logger gain no handler.
- `REQ-004`: The logging-port decision records the verbose-mode exception, and the `/debug` rows describe the new behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify: add `enable_debug_handlers` and `disable_debug_handlers` with a module registry, reusing `_RedactingFormatter` and `_apply_log_dir_override`. | The redacting formatter is private to this module. | REQ-001, REQ-003 / AC-1, AC-2, AC-3 | `_RedactingFormatter`, `_apply_log_dir_override`, `_fallback_logger`; module is 8530 B (checked in Step 3). | `tests/shared/test_logger.py` | Verified |
| `tests/shared/test_logger.py` | Modify: add tests for enable, disable, idempotence, level restore, redaction and the unopenable log file. | New helper behavior. | REQ-001, REQ-003 / AC-1, AC-2, AC-3 | Existing test module of `shared.logger` (checked in Step 3). | itself | Verified |
| `scripts/agent/commands/cmd_debug.py` | Modify: replace `_DEBUG_LOGGER_NAMES` and `_set_log_level` with calls to the helper pair on `agent`. | The configured names match no logger. | REQ-002 / AC-1, AC-4 | `_DEBUG_LOGGER_NAMES = ("agent_repl", "orchestrator")` (checked in Step 2). | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Verified |
| `tests/agent/commands/test_agent_rag.py` | Modify: replace the logger-name assertions with real-log-file tests of verbose and normal. | They pin the defect. | REQ-002, REQ-003 / AC-1, AC-3, AC-4 | `assert "agent_repl" in names` in both tests (checked in Step 2). | itself | Verified |
| `tests/agent/commands/test_cmd_debug.py` | Modify: replace the `logging.getLogger` patches with patches of the helper pair. | The patched `SimpleNamespace` loggers have no handler methods. | REQ-002 / AC-4 | `patch("logging.getLogger")` in the verbose and normal tests and `_run_verbose` (checked in Step 3). | itself | Verified |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify: add the verbose-mode exception to the logging-port decision. | The decision states only `Logger`-side records reach `agent.log`. | REQ-004 / AC-5 | `### Logging-port decision (2026-12-21)`, bullets `No root handler` and `Migration constraints` (checked in Step 3). | N/A: documentation | Verified |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify: rewrite the two `/debug` rows for verbose and normal. | They describe loggers that do not exist. | REQ-004 / AC-5 | Rows `/debug verbose` and `/debug normal` (checked in Step 3). | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Its `/debug` row stays accurate. | REQ-004 |
| `scripts/agent/commands/command_defs_list.py` | The `/debug` help text stays accurate. | REQ-002 |
| `scripts/agent/tool_runner.py` | A `getLogger` module with a DEBUG call, used by the acceptance test name. | AC-1 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): After `/debug verbose` (also run twice), one DEBUG record from the `agent.tool_runner` logger appears exactly once in the agent log; after `/debug normal` a further record does not.
- `AC-2` (REQ-001): A registered secret in such a record is written redacted.
- `AC-3` (REQ-003): A WARNING from an `agent.*` `getLogger` logger appears on stderr in verbose and normal mode, and no third-party or root logger gains a handler.
- `AC-4` (REQ-002): `rg -n '_DEBUG_LOGGER_NAMES|agent_repl' scripts/agent/commands tests/agent/commands` returns nothing and the updated tests pass.
- `AC-5` (REQ-004): The decision section and the `/debug` rows describe the verbose handlers and their scope, and `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`: helper tests in `tests/shared/test_logger.py` with a temporary logger name, `LLMAGENT_LOG_DIR` log file, and restore of handlers and level in teardown.
- `REQ-002`, `REQ-003`: command tests that write real records and read the log file and `capsys`/a replaced stderr.

## Documentation Impact
Update `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (logging-port decision, REQ-004) and `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` (`/debug` rows).

## Assumptions
- Verbose covers every `agent.*` `getLogger` module (the Issue's resolved recommendation).
- Owner decision (logging-port exception). Options: (a) handlers on the `agent` package logger while verbose; (b) a root handler; (c) remove the subcommands; (d) convert modules to `Logger`. Chosen: (a). Reason: it is not a root handler, takes no third-party records, reuses the existing destination and redaction, whereas (b) and (d) need their own logging decision and (c) removes a command cliplc009 relies on. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not an individually given approval.
- DEBUG arguments of agent modules are redacted by value and Bearer rules only, as `Logger`-side records are; verbose is an explicit operator action.
- `Logger`-side `agent.*` loggers keep `propagate=False` and their own INFO level, so verbose neither duplicates nor adds their records.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify | Low | 5 | High (91% single author) | not applicable (rsynced) |
| `tests/shared/test_logger.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_debug.py` | Modify | Low | 6 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_rag.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_debug.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B. Decision (alternatives in Assumptions): `enable_debug_handlers(name, log_file)` records the previous level in a module registry and returns without change when the name is already registered; `disable_debug_handlers(name)` removes and closes the registered handlers, restores the level, and is a no-op when not registered. An `OSError` on the file handler logs through `_fallback_logger` and still attaches the stderr handler. Once a handler exists on the chain the `lastResort` handler is silent, hence the WARNING stderr handler. `cmd_debug` keeps the printed `Log level:` messages and Repository Context block. Architecture: `agent` to `shared` is an allowed direction; no new import edge. Consumer scan: `_DEBUG_LOGGER_NAMES` and `_set_log_level` are used only in `cmd_debug.py` and its tests; the new functions are additive. Operational: no port, DB or MCP change. Fallout check: `logger.py` stays far below 32768 B; no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Add the helper pair and its tests**
   - [ ] Add the enable and disable functions in `scripts/shared/logger.py` (REQ-001, REQ-003)
   - [ ] Add their tests in `tests/shared/test_logger.py` (REQ-001, REQ-003)
2. **Phase 2: Wire the command and replace the tests**
   - [ ] Replace the name list with the helper calls in `scripts/agent/commands/cmd_debug.py` (REQ-002)
   - [ ] Rewrite the assertions in `tests/agent/commands/test_agent_rag.py` to use a real log file (REQ-002, REQ-003)
   - [ ] Replace the `logging.getLogger` patches in `tests/agent/commands/test_cmd_debug.py` (REQ-002)
3. **Phase 3: Update documentation**
   - [ ] Add the exception to `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (REQ-004)
   - [ ] Rewrite the rows in `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` (REQ-004)
4. **Phase 4: Verify and hand off deploy**
   - [ ] Run `ruff`, `mypy`, `lint-imports`, the affected tests, the section 7 coverage check for the two `scripts/` files and `tools/run_validation_gates.py` (REQ-001, REQ-002)
   - [ ] Hand off the deploy of `scripts/shared/logger.py` and `scripts/agent/commands/cmd_debug.py` to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Affected tests | Unit | `uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_agent_rag.py tests/shared/test_logger.py -q` | All pass | Pass (56 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n '_DEBUG_LOGGER_NAMES\|agent_repl' scripts/agent/commands tests/agent/commands` | No match after the change | 6 matching lines before the change (fails as expected) |

## Risks
- **Risk**: Handlers leak into other tests → **Mitigation**: Tests disable them in teardown.
- **Risk**: Unredacted structured content in DEBUG arguments → **Mitigation**: Same redaction rules as existing log records; recorded in the decision text.
- **Risk**: Verbose output floods the terminal → **Mitigation**: stderr takes WARNING only; DEBUG goes to the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Logger helper | Completed | — | 20261223-152755 |  |
| 2 | Command and tests | Completed | — | 20261223-152755 |  |
| 3 | Decision text and rows | Completed | — | 20261223-152755 |  |
| 4 | Gates and deploy hand-off | Completed | — | 20261223-152755 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151028_01_scripts_shared_logger.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-151028_03_scripts_agent_commands_cmd_debug.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-151028_06_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-151028_07_docs_23_agent_agent_07_09_cli-and-commands-slash-commands-workflow-debug.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003821_cmdref001_debug-command-wrong-loggers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021348
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/shared/logger.py`, `tests/shared/test_logger.py`, `scripts/agent/commands/cmd_debug.py`, `tests/agent/commands/test_agent_rag.py`, `tests/agent/commands/test_cmd_debug.py`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: attach and detach | `scripts/shared/logger.py` | 1, 4 | AC-1, AC-2, AC-3 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria: WARNING and third-party | `scripts/shared/logger.py` | 1, 4 | AC-1, AC-2, AC-3 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-001 | Required Changes: attach and detach | `tests/shared/test_logger.py` | 1 | AC-1, AC-2, AC-3 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria: WARNING and third-party | `tests/shared/test_logger.py` | 1 | AC-1, AC-2, AC-3 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-002 | Required Changes: remove the name list | `scripts/agent/commands/cmd_debug.py` | 2, 4 | AC-1, AC-4 | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: remove the name list | `tests/agent/commands/test_agent_rag.py` | 2 | AC-1, AC-3, AC-4 | `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria: WARNING and third-party | `tests/agent/commands/test_agent_rag.py` | 2 | AC-1, AC-3, AC-4 | `tests/agent/commands/test_agent_rag.py` | Explicit in issue |
| REQ-002 | Required Changes: remove the name list | `tests/agent/commands/test_cmd_debug.py` | 2 | AC-4 | `tests/agent/commands/test_cmd_debug.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: record the exception | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 3 | AC-5 | gates | Explicit in issue |
| REQ-004 | Required Changes: record the exception | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | 3 | AC-5 | gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151028 -->
