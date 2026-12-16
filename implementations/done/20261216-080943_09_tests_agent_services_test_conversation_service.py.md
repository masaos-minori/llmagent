## Goal

- Update the pinned call-shape assertion at tests/agent/services/test_conversation_service.py:96 from `for_context.assert_called_once_with(ctx)` to `assert_called_once_with(ctx, view=None)`: `clear_conversation` now always passes `view=out`, and the no-port caller must keep the log-only fallback (REQ-003).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001: the patch block is at :92-94 and the assertion at :96; the module's other `for_context` patch sites (:40, :108, :187) do not assert call args and stay byte-identical.
- The assertion doubles as the headless-case lock: `view=None` is what keeps a port-less `clear_conversation(ctx)` call on the logging fallback (AC-2 case b at the service level).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Explicit `view=None` rather than omitting the keyword: the assertion proves the service passes the parameter it now owns, which is the behavior the Plan adds.

## Alternatives considered

- Leave the assertion unchanged and let it fail (rejected - the suite must be green in the same commit).
- Assert `view=out` with a spy on the port (rejected - this test has no port; the new view-case test in sibling procedure 07 covers that branch).

## Implementation

### Target file
`tests/agent/services/test_conversation_service.py`

### Procedure

1. In commit 1 (Plan phase 3): edit only the :96 assertion; run `uv run pytest tests/agent/services/test_conversation_service.py -q` - unchanged outcomes.

### Method

- One assertion gains the `view=None` keyword.

### Details

- Collections unchanged; the module's `clear_conversation` result-shape tests are untouched.

## Compatibility considerations

- Test-only.

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- The suite is green with only the :96 line differing from HEAD (Validation plan, Call-shape pins).

## Completion criteria

- The port-less clear path is pinned to the documented fallback (REQ-003; AC-2).

## Out of Scope

- the service signature (sibling procedure 03) and the commands-side assertion (sibling procedure 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the :96 for_context assertion to view=None | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Run the conversation-service suite green | Completed | — | 2026-12-17 | AC-2, AC-6 |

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
- **Related target files**: `tests/agent/services/test_conversation_service.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the patch block sits at :96-99 and the pinned assertion at :101 `for_context.assert_called_once_with(ctx)` (census :92-94/:96, shifted by predecessor additions); the file's other patch sites (:45, :113, :192) assert no call args and stay outside this procedure's hunk.
- Executed in commit eb9469616: only the :101 line changed, to `for_context.assert_called_once_with(ctx, view=None)` - pinning that `clear_conversation` now always passes `view=out` and that a caller without a port keeps the log-only fallback (REQ-003); no other line touched. Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `uv run pytest tests/agent/services/test_conversation_service.py -q` - 17 collected, unchanged outcomes (AC-6). Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
