## Goal

Document the `/session retention` subcommand in the session command chapter: the command table row and the off-loop subcommand list entry (REQ-012; AC-07).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The plan's citation `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:70-74` covers the end of the command table and the off-loop paragraph; the row is placed inside the session-maintenance group, after `/session recover` (`:67`), so the RAG rows at `:68-70` stay a separate group.
- The usage line has no arguments: the policy comes from configuration, so the registry spec has no `ArgSpec` (Plan row 13 decision). The docs row therefore shows the bare usage, which is also what `tools/check_docs_consistency.py`'s command-contract check compares against the registry.
- The command must exist in `command_defs_list.py` before this row is written, since `check_command_drift` (`tools/_docs_consistency_lib.py:278-326`, the shared command-drift block starting at `:253`) compares the docs against `_COMMANDS`.
- The file is 11837 B, below `MAX_SIZE` (`tools/check_docs_structure.py:41`), and has no entry in `tools/_docs_size_exceptions.py`.

## Design decisions

- The row states what the command does and the job-record consequence, not the numeric policy, so the sentence stays correct when the configured values change.
- The off-loop paragraph at `:74` is extended with the subcommand name only; the cancellation semantics sentence already covers a `COOPERATIVE` job, which is the profile Plan row 11 declares, so no new wording about cancellation is needed.

## Alternatives considered

- Describing the run in the memory chapter instead of the command chapter: rejected, `check_command_coverage` requires each registered command to appear in a per-command chapter, and the session chapter is the one that owns this command group.

## Implementation
### Target file
`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Procedure
- Add one table row for `/session retention` after the `/session recover` row (`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:67`), stating that it runs the Episodic retention policy as a maintenance job and reports the job id and terminal state.
- Add `/session retention` to the list in the off-loop paragraph at `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:74`.

### Method

- One table row and one name in an existing list; no new section and no change to the Job records subsection.

### Details

- The usage code span must be exactly `/session retention`, matching the registry entry; a documented code span that is not a registered usage is a finding.
- The approval level is stated as the confirm-level profile, which is the same shape the chapter's Job records subsection already uses (`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:76-86`), so the row does not restate the level mechanism.
- The row does not name the engine module, which `skills/DESIGN.md` Docs content policy treats as implementation-location mapping; the module statement belongs to `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (Plan row 33).

## Compatibility considerations

- Existing rows are unchanged, so the command-index and chapter cross-checks stay green once Plan row 13 registers the spec.
- The usage text in `scripts/agent/commands/cmd_session.py:353-364` and the help string at `scripts/agent/commands/command_defs_list.py:107` list the same actions; this chapter must agree with the registry, which is what `tests/agent/commands/test_command_registry_consistency.py` asserts.

## Security considerations

N/A: documentation only; the approval requirement is stated by the existing Job records subsection.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Command coverage and contracts | `uv run python tools/check_docs_consistency.py --domain agent` | Pass |
| Registry and usage consistency | `uv run pytest tests/agent/commands/test_command_registry_consistency.py` | Pass |
| Docs structure | `uv run python tools/check_docs_structure.py` | Pass |

## Completion criteria

The session chapter lists `/session retention` as a command table row with the usage the registry renders, names it in the off-loop list, and the docs consistency checks report no drift with the registry.

## Out of Scope

- The command spec itself (Plan row 13) and the dispatch entry (Plan row 15).
- The subcommand-to-service mapping, which is Plan row 32.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the command table row and the off-loop list entry | Completed | 20261203-144755 | 20261203-144755 | Step 1 executed after Plan row 13 registered the spec. The table row is placed after the /session recover row and names the usage exactly as the registry renders it, states the confirm approval profile, and reports the job id and terminal state. /session retention is added to the off-loop list. |
| 2 | Run the docs consistency, registry consistency, and structure gates | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed. check_docs_consistency --domain agent reports no finding, tests/agent/commands/test_command_registry_consistency.py passes 13 tests, and check_docs_structure passes. The usage code span matches the registered SubcommandSpec, which is what closes Plan row 13 step 3. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The docs row cannot be added before the command is registered in `command_defs_list.py` (Plan row 13) | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-012` (the command chapter for `/session retention`)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`
