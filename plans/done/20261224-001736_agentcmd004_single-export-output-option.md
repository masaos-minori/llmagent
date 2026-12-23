## Goal
- /session export names its file only with --output and writes through the command output port.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after session004 and session005 (cmd_session.py and test_agent_cmd_session.py) and after agentcmd002 (agent_07_07 and command_defs_list.py).

## Background
- `_parse_export_args` calls `--output` canonical and carries extra conflict checks for the positional form.
- `write_export` is called without `out=self._out`.

## Problem
Duplicate syntax and output that bypasses the injected port.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep --output only and pass self._out to write_export.

## Requirements
- `REQ-001`: A positional output file is a usage error naming --output, and md, markdown, json, and --output behave as before.
- `REQ-002`: Export content and messages go through the command output port.
- `REQ-003`: Help text and the document show only --output.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify: raise a usage error naming --output for any positional token, keep the repeated-flag check, pass out=self._out to write_export, and update the docstrings. | The syntax is duplicated and the port is bypassed. | REQ-001, REQ-002; AC-1, AC-2 | _parse_export_args, _session_export (checked in Step 2) | `tests/agent/commands/test_command_arg_parsing.py`, `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify: remove the file ArgSpec and the [file] text from the /session help. | The positional form is removed. | REQ-003; AC-3 | CommandDef /session export (checked in Step 2) | `tests/agent/commands/test_command_arg_parsing.py` | Verified |
| `tests/agent/commands/test_command_arg_parsing.py` | Modify: update USAGE and the parse cases so positional files are errors naming --output. | The contract changes. | REQ-001, REQ-003; AC-1, AC-3 | test_parse_export_args (checked in Step 2) | `tests/agent/commands/test_command_arg_parsing.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: use --output in the file export test and assert the output port is passed to write_export. | The positional form is rejected. | REQ-001, REQ-002; AC-1, AC-2 | test_export_to_file (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify: remove the positional file from the export syntax and paragraph. | It documents the removed form. | REQ-003; AC-3 | /session export row (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/export_formatter.py` | write_export already accepts out. | REQ-002 |
| `scripts/agent/commands/utils.py` | parse_command_args separates flags from positionals. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Parse tests show positional files raise a usage error containing --output and the flag cases return the same values.
- `AC-2` (`REQ-002`): A test asserts write_export receives the command's output port.
- `AC-3` (`REQ-003`): rg -n -e 'json\] \[file\]' -e 'json \[file\]' scripts docs finds nothing.

## Tests
- tests/agent/commands/test_command_arg_parsing.py
- tests/agent/commands/test_agent_cmd_session.py

## Documentation Impact
agent_07_07.

## Assumptions
- No script relies on the positional form.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_command_arg_parsing.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The positional check precedes flag handling.

## Implementation steps
1. **Phase 1: Change command**
   - [ ] Parser, output port, help. (REQ-001, REQ-002, REQ-003; `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`)
2. **Phase 2: Update tests**
   - [ ] Adjust cases. (REQ-001, REQ-002; `tests/agent/commands/test_command_arg_parsing.py`, `tests/agent/commands/test_agent_cmd_session.py`)
3. **Phase 3: Document**
   - [ ] Update the page. (REQ-003; `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/commands/test_command_arg_parsing.py tests/agent/commands/test_agent_cmd_session.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Users type the old form. → **Mitigation**: The error names --output.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change command | Completed | — | 20261224-015254 |  |
| 2 | Update tests | Completed | — | 20261224-015254 |  |
| 3 | Document | Completed | — | 20261224-015254 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003759_01_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003759_02_scripts_agent_commands_command_defs_list.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003759_03_tests_agent_commands_test_command_arg_parsing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003759_05_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234949_agentcmd004_single-export-output-option.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001736
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`, `tests/agent/commands/test_command_arg_parsing.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_command_arg_parsing.py`, `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_command_arg_parsing.py`, `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/commands/command_defs_list.py` | 1 | AC-3 | `tests/agent/commands/test_command_arg_parsing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_command_arg_parsing.py` | 2 | AC-1, AC-3 | `tests/agent/commands/test_command_arg_parsing.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/commands/test_command_arg_parsing.py` | 2 | AC-1, AC-3 | `tests/agent/commands/test_command_arg_parsing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003759 -->
