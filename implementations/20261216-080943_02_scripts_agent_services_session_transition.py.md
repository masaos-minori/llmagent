## Goal

- Delete `_LogWarningSink` (scripts/agent/services/session_transition.py:47-52), extend the `agent.session_persister` import at :32 to also import `LogWarningSink` and `WarningSink`, and give `for_context` (:95-100) the selection rule `def for_context(cls, ctx: AgentContext, *, view: WarningSink | None = None)` building `SessionPersister(ctx, store, view if view is not None else LogWarningSink())` (REQ-002).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001 (223 lines): `_LogWarningSink` spans :47-52 (its log line is :52); `for_context` is the classmethod at :95 with the docstring at :96, the store expression at :97-99, and the hard-coded construction `cls(ctx, SessionPersister(ctx, store, _LogWarningSink()))` at :100; the import block is :29-32 with `from agent.session_persister import SessionPersister` at :32 (the sessrev006 procedure repoints the :29 lifecycle-import line, a disjoint row).
- `_finalize_old_session` (:147-178) logs its own "Old-session ..." texts directly (lines :161, :169, :176) and does not route through the sink - untouched by this Plan.
- Sequencing: the sessrev008 procedure removes the `correlation_id` field at :63 and its `_capture()` assignment at :75 - adjacent rows, declared 008-first (Plan Dependencies).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- One construction point owns the routing (Plan Design decision 2): `for_context` is the only production site without a view, so the fallback decision belongs there; giving `SessionPersister` its own `select_sink(ctx)` factory would re-derive the decision inside the consumer - the pattern this Plan removes.
- Backward-compatible keyword: `view` is keyword-only with a `None` default, so the six existing `for_context(ctx)` patch sites and every test call keep compiling (Compatibility impact).

## Alternatives considered

- Keep `_LogWarningSink` as a thin alias of the new class (rejected - AC-1 greps `_LogWarningSink` empty across scripts/ and tests/).
- Make the view parameter positional (rejected - every existing caller passes only ctx; a keyword-only parameter is what keeps them signature-compatible).

## Implementation

### Target file
`scripts/agent/services/session_transition.py`

### Procedure

1. In commit 1 (Plan phase 3): delete the class block :47-52; rewrite the :32 import as `from agent.session_persister import LogWarningSink, SessionPersister, WarningSink`; add the keyword-only `view` parameter to the :95 signature and replace only the sink argument on :100 with `view if view is not None else LogWarningSink()`.
2. `_capture` (:67-77), `_finalize_old_session` (:147-178), `_commit`, `_commit_clear`, `_rollback` (:197-208), and the refusal logic stay byte-identical (Constraint bullet 2); the :96 docstring stays true as written.
3. Run `uv run pytest tests/agent/services/test_session_transition.py -q` with the sibling rows: 21 collected post-007 plus the two new tests = 23 (19 + 2 at HEAD, re-measured), all green.

### Method

- Class deleted, one import line extended, one signature and one sink argument changed.

### Details

- AC-1 expectation: `for_context` builds `SessionPersister(ctx, store, view if view is not None else LogWarningSink())` - the Validation plan's "One rule" row reads this body.
- The headless fallback stays the same object shape and message as today, so the headless outcome is log-only (AC-2 case b).

## Compatibility considerations

- Signature change is additive: production callers are scripts/agent/commands/cmd_session.py:539 and scripts/agent/services/conversation_service.py:36 (both updated in the same commit by sibling procedures 03/05); test patch sites are unaffected.

## Security considerations

- No I/O change; warning routing only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "_LogWarningSink" scripts/ tests/`: no match (AC-1).
- `git diff`: deletion block, import line, `for_context` signature and sink argument only (AC-1).

## Completion criteria

- The transition service no longer owns a sink type; it selects the one published fallback when no port is passed (REQ-002; AC-1, AC-2).

## Out of Scope

- the new class itself (sibling procedure 01), the handler threading (sibling procedures 03-05), and the import-block repoint sessrev006 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete _LogWarningSink; extend the session_persister import | Pending | — | — | REQ-002; commit 1; Plan step 3 |
| 2 | Add the view keyword and fallback selection to for_context | Pending | — | — | REQ-002; commit 1; Plan step 3 |
| 3 | Run the transition suite with the sibling rows landed | Pending | — | — | AC-2, AC-6 |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `scripts/agent/services/session_transition.py`
