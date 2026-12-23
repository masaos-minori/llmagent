## Goal
- The reload outcome carries no never-filled or never-read field.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: no frozen plan shares these files.

## Background
- `ConfigReloadOutcome.source_files` is assigned in `cmd_config.py` and never read; `skipped` is read there but only a test constructor writes it.

## Problem
A SKIP output block that cannot appear.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete skipped and source_files, the SKIP block, and the unused import.

## Requirements
- `REQ-001`: ConfigReloadOutcome has no skipped or source_files field and /reload output is unchanged for every producible outcome.
- `REQ-002`: The hot-reload documents list no SKIP category.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/config_reload.py` | Modify: delete both fields and remove skipped from the docstrings. | skipped is never written and source_files never read. | REQ-001; AC-1 | rg -e '\.skipped' -e 'source_files' scripts (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/services/test_config_reload.py` | Verified |
| `scripts/agent/commands/cmd_config.py` | Modify: delete the SKIP block, the source_files assignment, and the _BASE_CONFIG_FILES import. | They use the removed fields. | REQ-001; AC-1 | cmd_config reload handler (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify: delete test_reload_shows_skipped_items and rename test_reload_shows_source_files to what it asserts. | They refer to the removed fields. | REQ-001; AC-1 | skipped=['debug'] (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tests/agent/services/test_config_reload.py` | Modify: rename the skip-or-restart classification test and comment to describe single classification of definition changes. | They mention the removed field. | REQ-001; AC-1 | test_no_item_classified_as_both_skipped_and_needs_restart (checked in Step 2) | `tests/agent/services/test_config_reload.py` | Verified |
| `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` | Modify: delete the Skipped row of the change classification table. | The category cannot appear. | REQ-002; AC-2 | [SKIP] row (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify: remove [SKIP] from the category list. | The category cannot appear. | REQ-002; AC-2 | Operational Impact of Changes (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/config_loader.py` | _BASE_CONFIG_FILES stays in use there. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n -e 'source_files' -e 'result\.skipped' -e 'skipped=' scripts/agent tests/agent finds nothing about the outcome and the reload tests pass.
- `AC-2` (`REQ-002`): rg -n '\[SKIP\]' docs/23_agent finds nothing.

## Tests
- tests/agent/commands/test_agent_cmd_config.py
- tests/agent/services/test_config_reload.py

## Documentation Impact
agent_07_06 and agent_08_01.

## Assumptions
- No external consumer constructs the outcome.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/config_reload.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/cmd_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/services/test_config_reload.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Deletion only.

## Implementation steps
1. **Phase 1: Delete**
   - [ ] Remove fields, block, and tests. (REQ-001; `scripts/agent/services/config_reload.py`, `scripts/agent/commands/cmd_config.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/services/test_config_reload.py`)
2. **Phase 2: Document**
   - [ ] Remove the category. (REQ-002; `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/commands/test_agent_cmd_config.py tests/agent/services/test_config_reload.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Another test constructs the outcome with a removed field. → **Mitigation**: Search for ConfigReloadOutcome( before running.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete | Completed | — | 20261224-015125 |  |
| 2 | Document | Completed | — | 20261224-015125 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003732_01_scripts_agent_services_config_reload.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003732_02_scripts_agent_commands_cmd_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003732_03_tests_agent_commands_test_agent_cmd_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003732_05_docs_23_agent_agent_07_06_cli-and-commands-hot-reload.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003732_06_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234946_agentcmd001_remove-dead-reload-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001723
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/services/config_reload.py`, `scripts/agent/commands/cmd_config.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/services/test_config_reload.py`, `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/config_reload.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/services/test_config_reload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_config.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_config.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_config_reload.py` | 1 | AC-1 | `tests/agent/services/test_config_reload.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003732 -->
