## Goal
- State in the `/session purge` table row that an invalid argument is rejected before a job is recorded (REQ-005; line 66).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `/session purge` row of the session-command table in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`.
- Plan: `plans/20261221-095139_cmdrev001_purge-phantom-completion.md`, row 4.

## Assumptions
- Sequencing: implement after the dispatcher document of this Plan (`implementations/20261221-103043_02_scripts_agent_commands_cmd_session.py.md`) so the page describes behavior that exists.
- No other Plan targets this page; `docs/00_index.md` does not list it, so no index edit is needed.

## Design decisions
- Add one clause to the existing row; keep the argument ranges and the kept-active-session sentence.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Procedure
1. In the `/session purge` row, after the list of rejected forms, add that an invalid argument is rejected with the usage line before any job is recorded, so no job record and no approval prompt appear for it.

### Method
- Re-read the row before editing (`rg -n "session purge \[--max-sessions" docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`).

### Details
- Do not edit other rows or generated blocks.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- The row says an invalid argument is rejected before a job is recorded, and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, and the other `/session` subcommand rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the rejection-before-job clause to the purge row | Completed | 20261221-183000 | 20261221-183518 | Changed: docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md line 66 row clause; docs/00_index.md confirmed not to list this page (no index edit) |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-183000 | 20261221-183518 | Doc gates Pass |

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
- **Requirement ID**: `REQ-005` (the docs say an invalid purge argument is rejected before a job is recorded)
- **Source issue**: issues/20261221-031935_cmdrev001_purge-phantom-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095139_cmdrev001_purge-phantom-completion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103043
- **Related target files**: `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`
