## Goal

- Give `clear_conversation` (scripts/agent/services/conversation_service.py:25-26) a keyword-only `out: WarningSink | None = None` parameter and pass it as `for_context(ctx, view=out)` at :36, so the `/clear` handler's presentation port reaches the transition service (REQ-003).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001: the signature is `async def clear_conversation(ctx: AgentContext, *, new_session: bool = False)` at :25-26 and the single `for_context` call is `await SessionTransitionService.for_context(ctx).clear_new()` at :36.
- Direction rule: `WarningSink` is imported from `agent.session_persister` (services -> agent top-level), mirroring scripts/agent/services/session_transition.py:32; importing from `agent.commands` would re-break the direction sessrev006 restored.
- `lintimports .` stays green because `.importlinter` declares no intra-agent contracts (Plan Testing Expectations, Static row).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Thread the port, do not look it up: the caller (`/clear`) owns the presentation port through `MixinBase._out` (scripts/agent/commands/mixin_base.py:50); the service only forwards it (Plan Design decision 2, rejected `AgentContext` sink-field alternative).
- `out=None` keeps today's log-only behavior for the plain `/clear` path and every test caller `clear_conversation(ctx)` - signature-compatible by default.

## Alternatives considered

- Have the handler call `SessionTransitionService.for_context` directly with its own `_out`, bypassing the service (rejected - `clear_conversation` is the owner of the clear transition's semantics, and the Plan pins the `test_conversation_service.py:96` call-shape assertion).

## Implementation

### Target file
`scripts/agent/services/conversation_service.py`

### Procedure

1. In commit 1 (Plan phase 3): add `out: WarningSink | None = None` to the keyword-only group at :26 and change :36 to `await SessionTransitionService.for_context(ctx, view=out).clear_new()`; add the `from agent.session_persister import WarningSink` import in the file's existing top-level import block.
2. Run `uv run pytest tests/agent/services/test_conversation_service.py tests/agent/test_session_correlation_refresh.py -q` with the sibling rows: the :96 assertion is updated by sibling procedure 09 and the real-ctx call at test_session_correlation_refresh.py:107 stays green unedited.

### Method

- One keyword-only parameter added; one call site gains `view=out`; one import added.

### Details

- AC-2 expectation: `clear_conversation(ctx)` callers (plain `/clear`, tests) keep today's behavior; the `/clear new` handler passes its port via sibling procedure 04.

## Compatibility considerations

- Additive signature; no caller today passes `out`, so no other call site changes.

## Security considerations

- No I/O change.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "for_context\(" scripts/`: scripts/agent/services/conversation_service.py passes `view=out` (Validation plan, One rule).
- `lintimports .` green with no contract change (AC-6).

## Completion criteria

- The clear-transition path can carry the operator's presentation port to the sink selection point (REQ-003; AC-2).

## Out of Scope

- the `/clear` handler call row (sibling procedure 04), the `for_context` signature (sibling procedure 02), and the pinned assertion update (sibling procedure 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the keyword-only out parameter and pass view=out | Completed | — | 2026-12-17 | REQ-003; commit 1; Plan step 3 |
| 2 | Add the agent.session_persister WarningSink import | Completed | — | 2026-12-17 | REQ-003; AC-6 |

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
- **Related target files**: `scripts/agent/services/conversation_service.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the file was 57 lines - `clear_conversation` at :25-27 (census :25-26, signature-compatible keyword group) and the `await SessionTransitionService.for_context(ctx).clear_new()` call at :36 were exact.
- Executed in commit eb9469616: `out: WarningSink | None = None` added to the keyword-only group, the call rewritten to `await SessionTransitionService.for_context(ctx, view=out).clear_new()`, and `from agent.session_persister import WarningSink` added to the file's existing top-level import block (REQ-003); `lint-imports` reports 10 kept / 0 broken, so the `agent.services -> agent` direction stays inside the import-layer contract. Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `tests/agent/services/test_conversation_service.py` (17 collected) and `tests/agent/test_session_correlation_refresh.py` (9 collected) green - the real-ctx call at `test_session_correlation_refresh.py:107` stayed green unedited because `out=None` keeps the old call shape valid. Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
