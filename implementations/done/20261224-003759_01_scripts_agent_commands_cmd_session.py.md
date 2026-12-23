## Goal
- Modify: raise a usage error naming --output for any positional token, keep the repeated-flag check, pass out=self._out to write_export, and update the docstrings.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/commands/cmd_session.py`, with its companion tests.

## Assumptions
- _parse_export_args, _session_export (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`
### Procedure
- Modify: raise a usage error naming --output for any positional token, keep the repeated-flag check, pass out=self._out to write_export, and update the docstrings.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A positional output file is a usage error naming --output, and md, markdown, json, and --output behave as before.
- `REQ-002`: Export content and messages go through the command output port.

### Companion test files
- `tests/agent/commands/test_agent_cmd_session.py`
  - Procedure: Modify: use --output in the file export test and assert the output port is passed to write_export.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Parse tests show positional files raise a usage error containing --output and the flag cases return the same values.
- A test asserts write_export receives the command's output port.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-015124 | 20261224-015124 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-015124 | 20261224-015124 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-015124 | 20261224-015124 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-234949_agentcmd004_single-export-output-option.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001736_agentcmd004_single-export-output-option.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003759
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`
