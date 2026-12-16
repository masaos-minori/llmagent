## Goal

- Add the fresh-summary regression (reset then persist: per-session keys fresh, process-lifetime keys carried, `counter_scopes` (new) present) and update `TestPersistSessionDiagnosticsRoundTrip.EXPECTED_KEYS` from 20 to 21 keys so the orjson roundtrip asserts the new key (REQ-004, REQ-005, REQ-008 row 2).

## Scope

**Release unit**: declaration + reset + summary reads + their test updates

## Assumptions

- Verified at HEAD 146f02001 (749 lines): 38 collected at HEAD (re-measured; 42 expected after the sessrev005 procedure lands - its four new tests plus this Plan's two make 44); `_ctx` seeds counters at :88-94 and sets `ctx.services = None` at :95; EXPECTED_KEYS holds exactly 20 keys at :304-323 (counted during revalidation); the `db` fixture sits at :73-80 in the state the sessrev005 procedure leaves it.
- The regression calls `agent.session_lifecycle.reset_session_stats(ctx)` on a seeded context (REQ-008 row 2 wording) - the imported-name delegation keeps the pinned None-services behavior (key present, value 0) verified against sibling procedure 03.
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- Fresh-summary pin (Plan Design/Validation): after reset, the persisted summary's per-session keys are fresh while `parse_errors`/`heartbeat_timeouts`/`reconnects`/`compress_count`/`fallback_truncate_count` keep their carried values, and `counter_scopes` (new) lists exactly those five keys (AC-4).
- The AC-2 subset check (every SessionStatsSnapshot field maps to a reset_session-covered field) is asserted here via dataclasses introspection over the RuntimeStats import already reachable in tests.

## Alternatives considered

- Only update EXPECTED_KEYS without the fresh/reset regression (rejected - REQ-008 names the persist-after-reset test as the summary-side carry-over proof).

## Implementation

### Target file
`tests/agent/test_session_persister.py`

### Procedure

1. In Plan phase 2 (tests land in the unit-1 commit): seed a context, call the relocated reset helper, run `persist_session_diagnostics` through the existing `db` fixture, assert fresh per-session keys, carried process-lifetime keys, and `counter_scopes` (new) presence; record the pre-change failure.
2. Update EXPECTED_KEYS to 21 keys and re-run `uv run pytest tests/agent/test_session_persister.py -q`: 44 collected (post-sessrev005 42 + 2, re-captured), all green.

### Method

- One new regression test class/function plus a one-entry EXPECTED_KEYS set update.

### Details

- Behavior locks untouched: `_ctx` seeding (:88-94), the `db` fixture as left by sessrev005, and the roundtrip body beyond EXPECTED_KEYS (AC-7).

## Compatibility considerations

- 21-key assertions only bind after the sibling 03 summary key lands - same commit (Release unit 1 atomicity reason).

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- 44 collected, all green; the roundtrip test asserts the 21-key set (AC-4).
- Pre-change red output recorded for the fresh-summary test (carry-over evidence).

## Completion criteria

- The persisted summary's fresh-per-session/carry-process-lifetime contract with `counter_scopes` (new) is pinned end-to-end (REQ-004, REQ-005, REQ-008; AC-4).

## Out of Scope

- the summary writer implementation (sibling procedure 03) and the transition regressions (sibling procedure 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the fresh-summary regression and record the pre-change failure output | Completed | — | 2026-12-17 | REQ-008; Plan step 2 |
| 2 | Update EXPECTED_KEYS to 21 keys and run the suite at 44 collected green | Completed | — | 2026-12-17 | REQ-004, REQ-005; AC-4 |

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
- **Requirement ID**: REQ-004, REQ-005, REQ-008
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `tests/agent/test_session_persister.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 097088026: the file is 863 lines - the sessrev005 Plan had landed as the declared predecessor (42 collected, 38 + 4; `db` fixture at :74 with the per-test failure injection, `_ctx` seeding at :85-97 with `ctx.services = None` at :97, `EXPECTED_KEYS` at 20 keys at :306-327), exactly the state UNK-02 expected; the 38-collected figure in the Assumptions is the pre-sessrev005 HEAD value, superseded as planned.
- Executed in commit 1b777ae00: the new `TestSessionResetSummaryContract` class holds the fresh-summary regression (seed a real `RuntimeStats` on the `_ctx` mock, `reset_session_stats(ctx)`, persist through the `db` fixture: seven per-session keys fresh - tokens `None` - while the five process-lifetime keys keep their seeded carried values and `counter_scopes` lists exactly the five keys) and the AC-2 subset check via `dataclasses` introspection plus `seeded.reset_session() == RuntimeStats()`; `EXPECTED_KEYS` gained `counter_scopes` (21 keys); `_ctx`, the `db` fixture and the roundtrip body beyond the key set are byte-identical (AC-7). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py grew 466 -> 490 lines in sessrev005 commit ef15c648d (getattr reads :415-417/:420-423 -> :439-441/:444-447, None extractions :386/:388 -> :410/:412); test_session_transition.py 387 -> 390 (pin :349 -> :352, patch targets :257/:361 -> :260/:364); test_session_persister.py 749 -> 863 (_ctx :85-97, EXPECTED_KEYS :306-327); agent_10_05 143 -> 144 (sessrev005 docs commit 94ffa88e9).
- Gates in the commit: failing-first record - the roundtrip test failed with `Extra items in the right set: 'counter_scopes'`, the fresh-summary test with `assert 7 == 0` (carried `partial_completions`), and the subset check with `AttributeError: 'RuntimeStats' object has no attribute 'reset_session'`; after commit 1's rows, 44 collected all green (42 + 2, AC-4) and the 21-key orjson roundtrip passes. Full gates Pass at base 097088026652b707282c0ea2166f7566d49a9792 (tests/agent 5787 = 5783 + 4 as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
