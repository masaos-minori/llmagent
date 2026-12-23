## Goal
- Modify: replace the toggle branch with a usage line naming the verbose and normal subcommands and update the docstrings.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/commands/cmd_debug.py`, with its companion tests.

## Assumptions
- cmd_debug _cmd_debug (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/commands/cmd_debug.py`
### Procedure
- Modify: replace the toggle branch with a usage line naming the verbose and normal subcommands and update the docstrings.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: debug_mode does not exist and /stats has no Debug mode row.
- `REQ-002`: Bare /debug writes a usage line and changes nothing, while verbose, normal, and unknown subcommands behave as before.

### Companion test files
- `tests/agent/commands/test_agent_rag.py`
  - Procedure: Modify: remove the debug_mode assignment from the context fixture.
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
- rg -n -e 'debug_mode' -e 'Debug mode' scripts tests finds nothing.
- Tests show bare /debug writes the usage line and the verbose and normal tests pass.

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
- **Source issue**: issues/done/20261223-234947_agentcmd002_remove-unused-debug-mode.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001729_agentcmd002_remove-unused-debug-mode.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003745
- **Related target files**: `scripts/agent/commands/cmd_debug.py`, `tests/agent/commands/test_agent_rag.py`
