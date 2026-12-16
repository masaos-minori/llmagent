## Goal

- Write the two-case selection tests first in tests/agent/services/test_session_transition.py: `test_for_context_view_receives_finalization_warning` (new) drives a warning through the deterministic scripts/agent/session_persister.py:458 diagnostics-save failure site and asserts a passed view received it; `test_for_context_without_view_logs_finalization_warning` (new) asserts the same warning lands in caplog with no view (REQ-006).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001 (387 lines): the module's fixture style is `ctx: SimpleNamespace` plus the `_service(ctx)` helper, and the caplog-pin pattern to copy is `test_a_memory_failure_only_warns_and_diagnostics_still_run` at :165-178 (caplog.at_level(logging.WARNING) plus message-substring assertions). 19 collected at HEAD (21 after the sessrev007 procedure lands; 23 with these two).
- The `for_context`-compatible ctx shape (session.session_id, diagnostics, cfg.diagnostics, cfg.db) is built from the module's existing fixtures plus the real-ctx pattern in tests/agent/test_session_correlation_refresh.py:107 (UNK-02: record the final shape in the report).
- The drive is behavior-level, not line-level: patch the constructed service's diagnostic store `save` with a RuntimeError side effect and await `service._persister.persist_session_diagnostics(service._persister.capture_snapshot())`, so the test survives predecessor line shifts (Plan Risks mitigation).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Failing-first (Issue AI Implementation Instruction): test (a) is red before phase 3 because today `for_context` accepts no `view` keyword - it defines the new rule's contract and is kept.
- Both branches pinned: (a) view present -> `write_warning` called once with text starting "Diagnostics could not be saved"; (b) view absent -> caplog carries "Session finalization: Diagnostics could not be saved" under the new `agent.session_persister` logger name and the spy is not called (AC-2).

## Alternatives considered

- Pin the rule through the command tests only (rejected - the Issue's Testing Expectations bullet 1 names the two-case test in this module).
- Drive a capacity warning instead of the diagnostics-save failure (rejected - :458 is the deterministic site the Plan's Tests section names).

## Implementation

### Target file
`tests/agent/services/test_session_transition.py`

### Procedure

1. In commit 1 (Plan phase 2, before any source edit): add the two tests; run `uv run pytest tests/agent/services/test_session_transition.py -q` and confirm test (a) fails with a `TypeError` on the unexpected `view` keyword while test (b) passes today's shape.
2. Do not modify any existing test in this file: the :165-178 caplog pins and the schema fixtures the sessrev013 procedure owns stay byte-identical (Behavior locks).

### Method

- Two tests appended; zero existing rows edited.

### Details

- Assertion text is a prefix match ("Diagnostics could not be saved") so the masked `format_sqlite_error()` suffix can vary with the sqlite-vec environment (cliplc009 masking contract).
- Test (b) asserts the formatted body, not the logger name, matching the module's existing caplog style.

## Compatibility considerations

- Additive tests; collections 19 -> 21 (post-007) -> 23.

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- Test (a) red after phase 2, green after phase 3 (AC-2, Validation plan "Operator-visible" row).
- 23 collected with the predecessor procedures landed (AC-6).

## Completion criteria

- Both branches of the sink-selection rule are pinned by tests written before the implementation (REQ-006; AC-2).

## Out of Scope

- the source rows the tests exercise (sibling procedures 01-05) and the two call-shape assertions (sibling procedures 08-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the view-present and view-absent tests (failing-first) | Completed | — | 2026-12-17 | REQ-006; commit 1; Plan step 2 |
| 2 | Confirm test (a) is red against the pre-change shape | Completed | — | 2026-12-17 | AC-2 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `tests/agent/services/test_session_transition.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the file is 439 lines, not the census'd 387 - the caplog memory-failure test sits at :195-208 (census :165-178), the `ctx` fixture (:56) builds a real `AgentSession`/`ConversationState`/`RuntimeStats` `SimpleNamespace` over the conn-patched fakes, and `_service` at :113 confirms the direct-construction style; 21 collected matched the post-007 prediction.
- UNK-02 resolved into a concrete shape: the drive extends the fixture ctx with a spy `DiagnosticStore` (`fetch` returns `[]`, so the only failure is the injected `save`), `ctx.cfg = SimpleNamespace(db=None)`, `services.llm = services.hist_mgr = None`, and patches `agent.workflow.state_store.StateStore` for the workflow-count reads - then calls `service._persister.persist_session_diagnostics(service._persister.capture_snapshot())`, reaching the deterministic drive site (pre-edit :498) through the real `for_context` build.
- Executed in commit eb9469616 phase 2 (failing-first, before any source edit): first run "1 failed, 22 passed" - test (a) `test_for_context_view_receives_finalization_warning` failed with exactly the planned `TypeError: SessionTransitionService.for_context() got an unexpected keyword argument 'view'`, and test (b) `test_for_context_without_view_logs_finalization_warning` passed against today's shape (the old `_LogWarningSink` logged the same body), proving the selection rule was unimplemented and the fallback body unchanged. After the source landed: 23 collected, all green; `git diff` shows additions only at the file tail - the :195-208 caplog pins and the sessrev013-owned schema fixtures are byte-identical (Behavior locks). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `tests/agent/services/test_session_transition.py` 23 collected all green (21 + 2); full `uv run pytest tests/agent` 5789 = 5787 + 2 (AC-2, AC-6). Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
