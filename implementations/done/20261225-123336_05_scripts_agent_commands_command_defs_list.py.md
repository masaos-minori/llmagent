## Goal
Modify the `/session` subcommand list: add `memory-rebuild-fts`.

## Scope
**Release unit**: segmentation

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`
### Procedure
1. Modify the `/session` subcommand list: add `memory-rebuild-fts`.
### Method
The dispatcher and help list read it.
### Details
- `REQ-005`: `/session memory-rebuild-fts` MUST rebuild the memory FTS index from `episodic_events` in one write transaction, report success only after the FTS row count equals the event count, and change no other table.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`.

## Completion criteria
- `REQ-005` / `AC-5` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125408 | 20261225-125408 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125408 | 20261225-125408 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125408 | 20261225-125408 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125408 | 20261225-125408 |  |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261224-211814_ltm002_japanese-memory-text-search.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095534_ltm002_japanese-memory-text-search.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123336
- **Related target files**: `scripts/agent/commands/command_defs_list.py`
