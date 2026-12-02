# Implementation Procedure: tests/eventbus/test_eventbus_health.py

## Goal
- Assert the new `latest_available_seq` key in the populated `/health` `retention` snapshot, while the
  existing assertion that pins the empty snapshot keeps passing (REQ-003, AC-003, AC-002). Test-only change.

## Scope
**Release unit**: N/A: not part of a release unit (Plan Phase 2; the declared unit covers Phases 1 and 3)

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`;
  `check_evidence_freshness.py` reports this file unchanged since that revision.
- Line 823 asserts `body["retention"] == {}` inside `TestCapacityRetentionSignals` (line 528), the
  read-failure case; the populated assertions name single keys (`:625`, `:648`, `:649`, `:686`), so no test
  pins the key count (re-confirmed in Step 3).
- The module is 36606 B; `tests/` is not covered by the module-size gate (`rules/tool-gates.md` row 21), so
  its size is not a gate finding, and the module keeps its existing test-taxonomy classification.
- Row 4 is a test row that names itself in `Related Tests`, so it is not a companion and keeps its own
  document.
- The health snapshot reporting is not covered by any existing ADR Invariant Verification Matrix row, so
  this test's node id cannot be added to an existing `cited:` list; the gap is recorded as Plan Unknown
  UNK-06. No new invariant row is created here, because a new invariant identifier is an owner decision.

## Design decisions
- Extend an existing populated-snapshot test rather than adding a new class, so the assertion sits with the
  evidence that already proves the snapshot is built from the seeded `retention_state` row
  (`_seed_retention_state`, line 197).
- Assert the value against the getter's result for the seeded store, not against a hand-typed constant, so
  the test documents the read-path contract.

## Alternatives considered
- Asserting the whole `retention` dictionary as a fixed key set: rejected, that would pin the key count and
  make the test the contract owner, which the documentation row 6 already is.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`

### Procedure
- In the populated-snapshot case in `TestCapacityRetentionSignals`, assert
  `body["retention"]["latest_available_seq"]` equals the value `get_latest_available_seq` returns for the
  seeded store.

### Method
- Use the existing fixtures (`monitoring_client`, `_enable_retention` at line 177, `_seed_retention_state` at
  line 197, `_insert_event`-style seeding of Events) so the populated snapshot has both floor and bound
  values from the same DB.
- Keep the disabled and read-failure assertions unchanged: the key must be absent when
  `retention_enabled` is false and when the state read raises (`:823`).

### Details
- English assertion messages, line length at most 88 characters (`rules/coding.md`).
- No wall-clock sleep; the module already uses the injected clock for the sweep tests.

## Compatibility considerations
- Consumers that read the snapshot key by key are unaffected, and no existing assertion pins the key count,
  so no existing test is weakened (Plan Risk 1).
- The pinned key list in `docs/24_eventbus/eventbus_10_health_endpoint.md` line 102 (procedure 06) must name
  the same key this test asserts.

## Security considerations
N/A: test-only change; `uv run bandit -c pyproject.toml` scans `scripts/`, not `tests/`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus/test_eventbus_health.py -q` — the new assertion passes and the empty-snapshot
  assertion still passes (AC-002, AC-003).
- `uv run python tools/check_test_taxonomy.py` — classification unchanged.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- Diff-scoped coverage `--fail-under=90` on `scripts/eventbus/health_route.py`, which requires this test to
  execute the new key assignment (AC-003).

## Completion criteria
- `/health` reports `latest_available_seq` in the populated snapshot and reports no key for a disabled
  retention task or a failed read (AC-002).
- This test executes the changed branch, so the diff-scoped coverage for `scripts/eventbus/health_route.py`
  stays at or above 90% (AC-003).

## Out of Scope
- Any change to the signal thresholds, readiness semantics, or other snapshot keys (`docs/24_eventbus/eventbus_07_configuration-and-operations.md` owns the retention threshold keys).
- The invariant citation edit for this test, which is blocked by the missing matrix row (UNK-06) and is not
  written by procedure 11.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the populated-snapshot assertion for `latest_available_seq` | Completed | 20261203-003400 | 20261203-003600 | Plan Phase 2; REQ-003; runs after procedures 01 and 02; Files: tests/eventbus/test_eventbus_health.py; assertion added to the populated-snapshot case test_retention_blocked_warning_keeps_readiness; the disabled and read-failure assertions, including :823, are unchanged |
| 2 | Run the targeted pytest, the test-taxonomy gate, and the diff-cover gate | Completed | 20261203-003400 | 20261203-003755 | rules/toolchain.md sections 6, 7 and 8; targeted pytest 67 passed; test-taxonomy gate no findings; diff-cover 100% from the end-of-batch coverage run |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. No blocking Unknown in the Plan; the citation gap (UNK-06) does not gate this row | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (snapshot test), `REQ-002` (the reporting surface the test asserts), `REQ-006` (blocked by UNK-06 for this test's node id)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `tests/eventbus/test_eventbus_health.py`
