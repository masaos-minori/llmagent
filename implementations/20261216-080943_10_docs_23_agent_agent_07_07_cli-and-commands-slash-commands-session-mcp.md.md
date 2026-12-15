## Goal

- Rewrite the `:39` sentence so the doc no longer claims finalization warnings "only log": state that the warning goes to the command output when the entry point has one and to the log otherwise, keeping the "messages are already saved" clause (REQ-007).

## Scope

**Release unit**: docs and index

## Assumptions

- Verified at HEAD 146f02001: :39 is the `/session load` transition paragraph and it ends "A failed finalization of the previous session only logs a warning, because that session's messages are already saved."
- Verification resolved the Issue's doc option: `agent_09_01` has no finalization-warning text, so this row plus one sentence in `agent_10_05` (sibling procedure 11) are the whole documentation change.
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- One sentence rewritten in place; no sink-implementation table and no new section (Issue Documentation Impact).

## Alternatives considered

- Add a paragraph describing `LogWarningSink` (rejected - the Issue caps the change at one or two sentences; the generated index owns the class description).

## Implementation

### Target file
`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Procedure

1. In the docs commit (Plan phase 4): replace the :39 sentence with the two-case wording (command output when the entry point has a port, log otherwise); every other clause of the paragraph stays verbatim.
2. Run `uv run python tools/check_docs_quality.py` with the sibling docs rows.

### Method

- One sentence rewritten.

### Details

- AC-5 gate: the doc no longer contains "only logs a warning" for this path.

## Compatibility considerations

- Doc-only; the rest of the slash-commands chapter byte-identical.

## Security considerations

- Documentation only.

## Rollback considerations

- The docs commit reverts alone (Release unit 2).

## Validation plan

- `agent_07_07:39` states the routing rule (AC-5).
- `check_docs_quality.py` green (AC-5).

## Completion criteria

- The command chapter describes the routing the code now implements (REQ-007; AC-5).

## Out of Scope

- the monitoring sentence (sibling procedure 11) and the generated index (sibling procedures 12-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the :39 only-logs-a-warning sentence | Pending | — | — | REQ-007; commit 2; Plan step 4 |
| 2 | Run the docs gates with the sibling docs rows | Pending | — | — | AC-5 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`
