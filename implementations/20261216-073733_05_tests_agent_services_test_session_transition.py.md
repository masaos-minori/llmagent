## Goal

- Add the two failing-first transition regressions: seed all nine `RuntimeStats` counters distinct nonzero, run `clear_new()` and `load()`, assert all nine fresh (tokens `None`, serialization `[]`/`0.0`, partial 0); both must fail against the pre-change code and are kept as regression coverage (REQ-008 row 1).

## Scope

**Release unit**: declaration + reset + summary reads + their test updates

## Assumptions

- Verified at HEAD 146f02001 (387 lines): 19 collected (re-measured during revalidation); the `pytest.mark.parametrize` shape for refusal cases exists at :293-296, the new tests follow the `:349` assertion style (`assert ctx.stats.stat_turns == 0` after clear_new, verified); patch-target rows :257 and :361 stay byte-identical (AC-7).
- Carry-over evidence: the fresh assertions fail pre-change for exactly the five carried fields (partial completions, both tokens, and via the summary path the foreign counters) - record the red output before implementing (Plan ## Tests 'Before/after' row, Issue AI Implementation Instruction step 1).
- Commit order is the Plan's Release units: commit 1 combines phases 2-3 (the two failing-first transition regressions, the fresh-summary regression, the reset declaration, the delegation, the typed reads, `counter_scopes` (new), and the EXPECTED_KEYS update are one atomic commit - any split leaves a suite red, e.g. 21-key roundtrip vs 20-key assembly); commit 2 is phases 4-5 (the `/clear` message wording and the three docs edits) closed by the gates.
- Verified at HEAD 146f02001 during revalidation: the replrev012 procedure `_02` landed in commit d7cf7d742 (no _safe remains; `_int_safe` reads at scripts/agent/commands/cmd_config_stats.py:75-84, direct reads at :72-74, :95-98), so the Plan's earlier 'pending procedure' assumption was corrected; the five `getattr` counter reads this Plan replaces sit at scripts/agent/session_persister.py:415-417 and :420-423 behind the collaborator `None` extractions at :386-388; `capture_snapshot()` is at :165-185 (not :387); `RuntimeStats` fields are at scripts/agent/context.py:281-292; test_agent_cmd_config.py seeds sit at :47-48, :86-92, :113, :139, :160-162 after the commands test-dedup commit 6fde27d82; 21 plan citations were corrected.

## Design decisions

- Failing-first contract (Plan Validation plan row 1): run the new tests against the pre-change tree first and capture the failure output as the carry-over record; the same tests then pin AC-1's nine-field freshness after commit 1 lands.
- Distinct nonzero seeds make a silent zero-write observable: each field's fresh value is asserted individually, including the UNK-01 serialization pair (dropped only if the owner rejects recommendation (b) - a two-assertion follow-up, Unknowns row).

## Alternatives considered

- Extend the existing :349 test with more asserts (rejected - REQ-008 names two new same-shape tests for the two transition paths; keeping the pinned test byte-identical preserves the behavior lock).

## Implementation

### Target file
`tests/agent/services/test_session_transition.py`

### Procedure

1. In Plan phase 2 (tests land in the unit-1 commit): write the two tests seeding all nine counters distinct nonzero through the existing `ctx` fixture, call `clear_new()` / `load()` through the existing `_service(ctx)` harness, assert the nine fresh values; record the failing run against the pre-change code.
2. After commit 1's implementation rows land: `uv run pytest tests/agent/services/test_session_transition.py -q` = 21 collected, all green.

### Method

- Two new parametrization-compatible test functions; zero edits to existing rows.

### Details

- Baseline delta: 19 -> 21 (Plan ## Tests; re-captured at execution).
- The new tests import nothing new - `ctx.stats` fields and the service harness already exist in the file.

## Compatibility considerations

- The pinned rows :257/:349/:361 stay green unedited - the four-field :349 behavior is a subset of the new nine-field assertions (Validation quality baseline).

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- Red-then-green record for both tests (AC-1: 'fail before the change and pass after').
- 21 collected with identical pre/post collection for every existing test (AC-6).

## Completion criteria

- Nine-field freshness after both transitions is pinned by kept regression tests (REQ-008; AC-1).

## Out of Scope

- the implementation rows (sibling procedures 01-03) and the persister test (sibling procedure 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the two failing-first regressions and record the pre-change failure output | Pending | — | — | REQ-008; Plan step 2; evidence recorded in the completion report |
| 2 | Confirm 21 collected green after the unit-1 commit lands | Pending | — | — | AC-1, AC-6 |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/done/20261214-111831_sessrev007_reset-all-session-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193200_sessrev007_reset-all-session-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-073733
- **Related target files**: `tests/agent/services/test_session_transition.py`
