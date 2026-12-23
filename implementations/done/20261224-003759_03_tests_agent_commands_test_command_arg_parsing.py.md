## Goal
- Modify: update USAGE and the parse cases so positional files are errors naming --output.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `tests/agent/commands/test_command_arg_parsing.py`.

## Assumptions
- test_parse_export_args (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/agent/commands/test_command_arg_parsing.py`
### Procedure
- Modify: update USAGE and the parse cases so positional files are errors naming --output.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A positional output file is a usage error naming --output, and md, markdown, json, and --output behave as before.
- `REQ-003`: Help text and the document show only --output.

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
- rg -n -e 'json\] \[file\]' -e 'json \[file\]' scripts docs finds nothing.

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/done/20261223-234949_agentcmd004_single-export-output-option.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001736_agentcmd004_single-export-output-option.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003759
- **Related target files**: `tests/agent/commands/test_command_arg_parsing.py`
