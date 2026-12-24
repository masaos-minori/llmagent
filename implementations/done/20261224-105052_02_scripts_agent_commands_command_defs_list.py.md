## Goal
- Modify: add the subcommand to the `/session` definition and help.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/commands/command_defs_list.py`.

## Assumptions
- the `/session` `CommandDef` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`
### Procedure
- Modify: add the subcommand to the `/session` definition and help.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `/session rag-recover [backup_path]` runs `recover_corruption` for the RAG target after confirmation.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- The command reaches the RAG target with the given backup path, and without confirmation it does not run.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-105350 | 20261224-105350 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-105350 | 20261224-105350 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-105350 | 20261224-105350 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-095522_dbrec001_add-rag-recovery-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104524_dbrec001_add-rag-recovery-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105052
- **Related target files**: `scripts/agent/commands/command_defs_list.py`
