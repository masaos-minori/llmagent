## Goal

- Update the pinned call-shape assertion at tests/agent/commands/test_agent_cmd_session.py:400 from `for_context.assert_called_once_with(cmd._ctx)` to `assert_called_once_with(cmd._ctx, view=cmd._out)` to match the `/session load` handler's new keyword (REQ-003).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001 (1729 lines): the patch is `patch("agent.services.session_transition.SessionTransitionService.for_context", ...)` at :395-397 and the assertion is at :400; 84 collected (re-measured).
- The other `for_context` patch sites at :418, :436, :451 assert on the mocked service's results, not on call args - byte-identical (verification census).
- Sequencing: the 004 and 008 procedures edit adjacent rows of the same test function (`SessionRow` fixture conversions around :400 and the `n_messages=9` kwarg removal at :390-392); the declared order 004 -> 008 -> 012 keeps the hunks sequential (UNK-01/UNK-03 re-read).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Update in the same commit as the handler row: the assertion is the load-path contract, so the behavior change and its pin land together (Release unit 1).

## Alternatives considered

- Relax the assertion to `assert_called_once()` (rejected - it would stop pinning the routing this Plan exists to establish).

## Implementation

### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure

1. In commit 1 (Plan phase 3): edit only the :400 assertion line; the patch block and every other assertion stay byte-identical.
2. Run `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: 84 collected, identical outcomes.

### Method

- One assertion gains the `view=cmd._out` keyword.

### Details

- The Plan touches no `SessionRestoreResult` construction row in this file - those are sessrev004/008 rows (Step 8b judgment).

## Compatibility considerations

- Test-only; collections identical (84/84).

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- 84 collected, identical outcomes with the handler row landed (AC-2, AC-6).

## Completion criteria

- The `/session load` call shape is pinned with the port threaded (REQ-003; AC-2).

## Out of Scope

- the handler row (sibling procedure 05) and the service-side assertion (sibling procedure 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the :400 for_context assertion | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Run the commands suite at 84 collected green | Completed | — | 2026-12-17 | AC-2, AC-6 |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the file is 1827 lines (census 1729) - the `for_context` patch block reads :398-401 and the pinned assertion sits at :404 `for_context.assert_called_once_with(cmd._ctx)` (census :400), shifted by the sessrev004 predecessor hunks; 85 collected (the pinned 84 plus the 004-added test, drift already recorded in the sessrev008 results).
- Executed in commit eb9469616: only the :404 line changed, to `for_context.assert_called_once_with(cmd._ctx, view=cmd._out)` (REQ-003); the patch block, the `SessionRestoreResult` construction and every other assertion are byte-identical, and the suite's other `for_context` patch sites (e.g. :422) assert no call args, so they needed no edit and got none. Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` - 85 collected, identical outcomes (AC-6). Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
