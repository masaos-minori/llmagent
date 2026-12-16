## Goal

- Make the `/session load` handler pass its port: the call at scripts/agent/commands/cmd_session.py:539 becomes `SessionTransitionService.for_context(self._ctx, view=self._out)` so a finalization warning during the load transition is terminal-visible (REQ-003).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001: the call is `result = await SessionTransitionService.for_context(self._ctx).load(` at :539 (the `.load(session_id)` continuation follows); the same class already uses `self._out` for its other outputs, and the export call site at :243 is unrelated to this Plan.
- Sequencing: the 003/004/008/009/011 procedures touch other rows of this file (session-list imports, DTO fixtures, `cmd_config` stats); this Plan edits only the :539 call - disjoint (Plan Assumptions, Step 8b).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Direct pass, no helper: `/session load` calls `for_context` itself, so it is the construction point the selection rule owns - no intermediate service is involved (contrast `/clear`, threaded via `clear_conversation`).

## Alternatives considered

- Resolve the port inside `for_context` from the context (rejected - Plan Design decision 2: `AgentContext` gains no sink field; the port is command-layer state).

## Implementation

### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure

1. In commit 1 (Plan phase 3): add `view=self._out` to the :539 call; the refusal handling and the result reporting rows stay byte-identical.
2. Run `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` with sibling procedure 08's assertion update landed: 84 collected, identical outcomes.

### Method

- One call gains a keyword argument.

### Details

- The pinned call-shape assertion this change forces lives in tests/agent/commands/test_agent_cmd_session.py:400 (sibling procedure 08); the other patch sites (:418, :436, :451) do not assert call args.

## Compatibility considerations

- Additive keyword; default `None` keeps every other `for_context` caller unchanged.

## Security considerations

- No I/O change beyond routing an existing warning to the existing writer.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "for_context\(" scripts/`: this handler passes `view=self._out` (Validation plan, One rule).

## Completion criteria

- A `/session load` finalization warning reaches the operator who ran the command (REQ-003; AC-2).

## Out of Scope

- the `for_context` signature (sibling procedure 02) and the pinned assertion (sibling procedure 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass view=self._out in the /session load handler call | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Run the commands suite at 84 collected with sibling 08 landed | Completed | — | 2026-12-17 | AC-2, AC-6 |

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
- **Related target files**: `scripts/agent/commands/cmd_session.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the pinned call line :539 had shifted to :525-527 (the file is 537 lines - the sessrev008 report-trim shrank it); the call read `SessionTransitionService.for_context(self._ctx).load(session_id)` with the refusal handling (:528-531) and the four-count result report (:533-537) content-identical to the census.
- Executed in commit eb9469616: the call became `SessionTransitionService.for_context(self._ctx, view=self._out).load(session_id)` (REQ-003; the `/session load` half of UNK-01's threading); the refusal handling and the result reporting rows are byte-identical - `git diff` shows only the call hunk. Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `tests/agent/commands/test_agent_cmd_session.py` ran with sibling procedure 08's assertion update landed: 85 collected, not the pinned 84 - the sessrev004 predecessor added one test in this file (drift already recorded in the sessrev008 results), outcomes identical. Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
