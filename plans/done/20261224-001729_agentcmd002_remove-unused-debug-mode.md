## Goal
- The debug mode flag that nothing consumes is gone and bare /debug prints usage.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after agentcmd001 (shared test_agent_cmd_config.py) and after mcpcall001 (shared context.py and agent_02).

## Background
- `debug_mode` is toggled in `cmd_debug.py` and shown in `cmd_config_stats.py`; nothing else reads it.
- An earlier plan (cmdrev002) kept it and recorded removal as pending owner confirmation.

## Problem
A user-visible switch with no effect.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the flag, toggle, and stats row; keep verbose and normal.

## Requirements
- `REQ-001`: debug_mode does not exist and /stats has no Debug mode row.
- `REQ-002`: Bare /debug writes a usage line and changes nothing, while verbose, normal, and unknown subcommands behave as before.
- `REQ-003`: Command documents describe only the log-level subcommands.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify: delete ConversationState.debug_mode. | Only the toggle and stats row use it. | REQ-001; AC-1 | rg debug_mode scripts (checked in Step 2) | `tests/agent/commands/test_cmd_debug.py` | Verified |
| `scripts/agent/commands/cmd_debug.py` | Modify: replace the toggle branch with a usage line naming the verbose and normal subcommands and update the docstrings. | The toggle has no effect. | REQ-001, REQ-002; AC-1, AC-2 | cmd_debug _cmd_debug (checked in Step 2) | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify: delete the debug_mode view field, its assignment, and the Debug mode row. | The flag is removed. | REQ-001; AC-1 | StatsViewModel.debug_mode (checked in Step 2) | `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify: change the /debug help text to describe only the verbose and normal log levels. | It advertises the toggle. | REQ-002; AC-2 | CommandDef /debug help (checked in Step 2) | `tests/agent/commands/test_command_registry_consistency.py` | Verified |
| `tests/agent/commands/test_cmd_debug.py` | Modify: replace the toggle tests with a usage-line test and drop debug_mode from the fixture. | The toggle is removed. | REQ-001, REQ-002; AC-1, AC-2 | test_debug_toggles_mode (checked in Step 2) | `tests/agent/commands/test_cmd_debug.py` | Verified |
| `tests/agent/commands/test_agent_rag.py` | Modify: remove the debug_mode assignment from the context fixture. | The attribute is removed. | REQ-001; AC-1 | ctx.conv.debug_mode = False (checked in Step 2) | `tests/agent/commands/test_agent_rag.py` | Verified |
| `tests/agent/commands/test_cmd_config_char.py` | Modify: remove the debug_mode assignment from the context fixture. | The attribute is removed. | REQ-001; AC-1 | ctx.conv.debug_mode = False (checked in Step 2) | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify: remove the debug_mode assignment from the context fixture. | The attribute is removed. | REQ-001; AC-1 | ctx.conv.debug_mode = False (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify: remove the debug_mode assignment from the context fixture. | The attribute is removed. | REQ-001; AC-1 | ctx.conv.debug_mode = False (checked in Step 2) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify: describe bare /debug as printing usage and drop debug mode wording. | It documents the toggle. | REQ-003; AC-3 | /debug table (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify: remove the current debug mode from the /stats description. | The row is removed. | REQ-003; AC-3 | /stats row (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify: describe /debug as log level control only. | It says Toggle debug mode. | REQ-003; AC-3 | command table (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify: remove debug mode from the session-scoped conversation state list. | The field is removed. | REQ-003; AC-3 | State grouping sentence (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/logger.py` | The verbose and normal handlers stay. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e 'debug_mode' -e 'Debug mode' scripts tests finds nothing.
- `AC-2` (`REQ-002`): Tests show bare /debug writes the usage line and the verbose and normal tests pass.
- `AC-3` (`REQ-003`): rg -n -i -e 'debug mode' -e 'debug flag' docs/23_agent finds nothing.

## Tests
- tests/agent/commands/test_cmd_debug.py
- tests/agent/commands/test_agent_rag.py
- tests/agent/commands/test_cmd_config_char.py
- tests/agent/commands/test_agent_cmd_config.py
- tests/agent/commands/test_agent_cmd_context.py
- tests/agent/commands/test_command_registry_consistency.py

## Documentation Impact
agent_07_09, agent_07_07, agent_07_03, agent_02.

## Assumptions
- The owner's instruction to remove unused features confirms the removal cmdrev002 left pending.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/cmd_debug.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_cmd_debug.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_rag.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Bare /debug writes one usage line through the output port.

## Implementation steps
1. **Phase 1: Delete flag**
   - [ ] Change the sources. (REQ-001, REQ-002; `scripts/agent/context.py`, `scripts/agent/commands/cmd_debug.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/command_defs_list.py`)
2. **Phase 2: Update tests**
   - [ ] Adjust tests. (REQ-001, REQ-002; `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py`, `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_agent_cmd_context.py`)
3. **Phase 3: Document**
   - [ ] Update pages. (REQ-003; `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `docs/23_agent/agent_02_runtime-architecture.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_agent_rag.py tests/agent/commands/test_cmd_config_char.py tests/agent/commands/test_agent_cmd_config.py tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_command_registry_consistency.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A user relies on the toggle output. → **Mitigation**: The usage line names the working subcommands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete flag | Completed | — | 20261224-015152 |  |
| 2 | Update tests | Completed | — | 20261224-015152 |  |
| 3 | Document | Completed | — | 20261224-015152 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003745_01_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003745_02_scripts_agent_commands_cmd_debug.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003745_03_scripts_agent_commands_cmd_config_stats.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003745_04_scripts_agent_commands_command_defs_list.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003745_05_tests_agent_commands_test_cmd_debug.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003745_09_tests_agent_commands_test_agent_cmd_context.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003745_10_docs_23_agent_agent_07_09_cli-and-commands-slash-commands-workflow-debug.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003745_11_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003745_12_docs_23_agent_agent_07_03_cli-and-commands-command-registry.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-003745_13_docs_23_agent_agent_02_runtime-architecture.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234947_agentcmd002_remove-unused-debug-mode.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001729
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/commands/cmd_debug.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/command_defs_list.py`, `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py`, `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_agent_cmd_context.py`, `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `docs/23_agent/agent_02_runtime-architecture.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/context.py` | 1 | AC-1 | `tests/agent/commands/test_cmd_debug.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_debug.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/cmd_debug.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_config_stats.py` | 1 | AC-1 | `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/command_defs_list.py` | 1 | AC-2 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_cmd_debug.py` | 2 | AC-1, AC-2 | `tests/agent/commands/test_cmd_debug.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/commands/test_cmd_debug.py` | 2 | AC-1, AC-2 | `tests/agent/commands/test_cmd_debug.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_rag.py` | 2 | AC-1 | `tests/agent/commands/test_agent_rag.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_cmd_config_char.py` | 2 | AC-1 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_config.py` | 2 | AC-1 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_context.py` | 2 | AC-1 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_02_runtime-architecture.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003745 -->
