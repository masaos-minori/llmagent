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
| 1 | Add the keyword-only out parameter and pass view=out | Pending | — | — | REQ-003; commit 1; Plan step 3 |
| 2 | Add the agent.session_persister WarningSink import | Pending | — | — | REQ-003; AC-6 |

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
