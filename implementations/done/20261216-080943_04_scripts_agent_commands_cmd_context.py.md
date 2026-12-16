## Goal

- Make the `/clear` handler pass its presentation port: the call at scripts/agent/commands/cmd_context.py:145 becomes `clear_conversation(self._ctx, new_session=new_session, out=self._out)` so a finalization warning raised during `/clear new` is terminal-visible (REQ-003).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001: the handler call is `result = await clear_conversation(self._ctx, new_session=new_session)` at :145, inside a handler that already uses `self._out` at :52, :61, :77; `_out` is `MixinBase._out: OutputPort` (scripts/agent/commands/mixin_base.py:50) - command-layer-owned, unchanged by this Plan.
- `tests/agent/commands/test_agent_cmd_context.py`'s `_cmd_clear` tests (patch helper :312-317, `test_clear_new_goes_through_the_transition_service` :339-348) patch `for_context` itself and assert on the mocked service's `clear_new`, never on `clear_conversation` kwargs - verified no edit needed.
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- The handler is the object that knows a terminal is waiting; the Plan passes the port it already owns rather than introducing a new one (Issue Acceptance Criteria: "A `/clear new` finalization warning is visible to the operator running the command").

## Alternatives considered

- Leave `/clear` log-only and only fix `/session load` (rejected - the Issue's AC names both entry points; the owner-confirmation revert path in the Plan's Assumptions is the only sanctioned deviation).

## Implementation

### Target file
`scripts/agent/commands/cmd_context.py`

### Procedure

1. In commit 1 (Plan phase 3): add `out=self._out` to the :145 call; the surrounding success/error output rows (:147, :149) stay byte-identical.
2. Run `uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/test_session_correlation_refresh.py -q` - green with no test edits (AC-2).

### Method

- One call gains a keyword argument.

### Details

- Plain `/clear` (no `new_session`) is unaffected in behavior: `clear_conversation` still routes through the same sink rule, and its `out` value is only consulted when the transition finalizes a session.

## Compatibility considerations

- Signature-compatible; the only other production caller is this handler.

## Security considerations

- No I/O change beyond routing an existing warning to the existing writer.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "clear_conversation(" scripts/agent/commands/cmd_context.py` shows `out=self._out` (AC-2).
- The `_cmd_clear` suite is green without edits (AC-2).

## Completion criteria

- A `/clear new` finalization warning reaches the operator who ran the command (REQ-003; AC-2).

## Out of Scope

- the service signature (sibling procedure 03) and the sink class (sibling procedure 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass out=self._out in the /clear handler call | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Run the cmd_context and correlation-refresh suites unedited | Completed | — | 2026-12-17 | AC-2, AC-6 |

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
- **Related target files**: `scripts/agent/commands/cmd_context.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: no drift - the `/clear` call `result = await clear_conversation(self._ctx, new_session=new_session)` was at :145 exactly as pinned, with the refusal line :147 and success line :149 in place.
- Executed in commit eb9469616: `out=self._out` added to the :145 call (the call now spans :145-147) so a finalization warning raised during `/clear new` reaches the terminal through the handler's own presentation port (REQ-003; UNK-01's recommended threading); the surrounding success/error output rows are byte-identical in the diff. Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `tests/agent/commands/test_agent_cmd_context.py` (67 collected) and `tests/agent/test_session_correlation_refresh.py` (9 collected) ran green with zero test edits - the `_cmd_clear` tests patch `for_context` but assert no call args (AC-2). Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
