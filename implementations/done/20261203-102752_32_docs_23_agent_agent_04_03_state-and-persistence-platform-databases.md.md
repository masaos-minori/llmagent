## Goal

Add the retention operation to this document's maintenance statement: the service-coverage operation list and the subcommand-to-service mapping (REQ-012; AC-07).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The two statements that name the operations are `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:55` (the operations `DbMaintenanceService` covers) and `:59` (the subcommand-to-service mapping); the plan's citation names only `:59`, and `:55` is added because the same claim requires both lists to agree.
- This document does not contain a job-record statement: job records are documented in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:76-86` (Plan row 31). The plan's wording "job-record operation list" is read as the operation list in this file, and the job-record sentence itself is not changed here.
- The file is 8191 B, below `MAX_SIZE` (`tools/check_docs_structure.py:41`), and has no entry in `tools/_docs_size_exceptions.py`.
- The service method exists before the mapping line names it, so this row runs after Plan row 10.

## Design decisions

- Only the two lists gain the operation name; the ownership sentences at `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:66` stay as they are, because the run deletes only Episodic rows and never session tables, which is what that sentence already states.
- The service wrapper is named as the component that owns the operation, consistent with the file's existing style, and no module path is added: `skills/DESIGN.md` Docs content policy treats an implementation-location statement as content to remove, and the engine module statement belongs to `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (Plan row 33).

## Alternatives considered

- Restating the job-record behavior here: rejected, the job records are owned by the command chapter, and restating them in the persistence chapter creates a second source that can drift.

## Implementation
### Target file
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`

### Procedure
- Add the retention operation to the operation list at `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:55`.
- Add `retention` to the subcommand list in the mapping line at `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:59`, in the `DbMaintenanceService` group.

### Method

- Two list changes; no new sentence and no change to the ownership or backup statements.

### Details

- `tools/check_docs_consistency.py --domain agent` verifies that documented slash commands are registered commands (`tools/_docs_consistency_lib.py:253-322`); it does not check that a mapping line names the right service, so the mapping's correctness is asserted by `tests/agent/commands/test_agent_cmd_session.py` (Plan row 23) and by review, not by the docs checker.
- The wording must not state numeric policy values (`skills/DESIGN.md` "No concrete configuration values").

## Compatibility considerations

- The retired `prune_old_memories()` statement in this file stays, since the plan keeps it removal-pending (SHARED-003).
- Existing sentences are unchanged, so the content-policy and structure checks stay clean.

## Security considerations

N/A: documentation only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Agent docs consistency | `uv run python tools/check_docs_consistency.py --domain agent` | Pass |
| Content policy and structure | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_structure.py` | No new finding |

## Completion criteria

Both the service-coverage list and the subcommand-to-service mapping name the retention operation, the ownership statements are unchanged, and the docs checks report no finding.

## Out of Scope

- The job-record description, which is Plan row 31.
- The service method (Plan row 10) and the engine module statement (Plan row 33).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the operation name to the two lists | Completed | 20261203-144755 | 20261203-144755 | Step 1 executed. The service-coverage list names Episodic retention in the DbMaintenanceService group and the boundary mapping line lists retention with the other session operations. No numeric policy value is written and the ownership and backup statements are unchanged. |
| 2 | Run the docs consistency and structure gates | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed. check_docs_consistency --domain agent reports no finding and check_docs_structure passes. As the procedure states, the mapping correctness is not machine-checked by the docs checker, and it was confirmed by review against the dispatch table in scripts/agent/commands/cmd_session.py, which routes retention through DbMaintenanceService. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-012` (the subcommand-to-service mapping for the retention operation)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
