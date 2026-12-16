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
| 1 | Rewrite the :39 only-logs-a-warning sentence | Completed | — | 2026-12-17 | REQ-007; commit 2; Plan step 4 |
| 2 | Run the docs gates with the sibling docs rows | Completed | — | 2026-12-17 | AC-5 |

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
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: no drift - `:39` is exactly the pinned `/session load` transition paragraph ending "A failed finalization of the previous session only logs a warning, because that session's messages are already saved."; the verification re-confirmed the doc-option resolution (no finalization-warning text in `agent_09_01`, so this row plus the sibling monitoring sentence is the whole documentation change).
- Executed in commit c9e1cf103: the sentence rewritten to "A failed finalization of the previous session warns through the command output when the entry point has a terminal port, and through the log otherwise, because that session's messages are already saved." - the two-case routing the code now implements, the "already saved" clause kept verbatim, every other clause of the paragraph byte-identical, and no sink table or new section added (REQ-007). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `rg "only logs a warning"` over this file reports no match (AC-5); `check_docs_quality.py` reports no issues (179 files checked) and `check_docs_consistency.py --domain agent` reports no issues with the sibling docs rows. Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
