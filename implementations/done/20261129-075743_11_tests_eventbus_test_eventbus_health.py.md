## Goal

Cover the new health signals at warning and critical level, the readiness-false rule on critical, and the unchanged 503-with-readiness-true behavior on warnings (REQ-004; AC-4).

## Scope
**Release unit**: N/A: test file for the retention-core unit (document 08)

- Extends `tests/eventbus/test_eventbus_health.py` (Plan row 11).

## Assumptions

- Existing assertions at `test_eventbus_health.py:181-223` cover the current gate and degraded reasons and must keep passing unchanged.
- Signal names and levels are those of document 08; thresholds come from `eventbus_test_config` overrides (`tests/eventbus/eventbus_helpers.py:110`).

## Design decisions

- One parametrized case per new signal: below-warning (`ok`), at-warning (503, `readiness` true), at-critical (readiness false for the disk and retention signals, `ok`-shaped liveness unchanged).
- Sizes and lag are steered by tmp_path databases of different sizes and by seeded `retention_state` rows, not by monkeypatching the route.

## Alternatives considered

- A new dedicated health-signal test file: rejected — the Plan row modifies the existing health module so the existing gate assertions stay adjacent to the new ones.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`

### Procedure

- Add a new test class alongside `TestHealth` with the parametrized level cases and the two readiness-flip cases (critical free disk / db size, retention-invariant failure).
- Add one case asserting a warning-only state still returns 503 with `readiness` true, mirroring the `:65-71` comment contract.

### Method

- Reuse the module's existing `client` and `monitoring_client` fixtures (`test_eventbus_health.py:24,57`) and `_wait_for` helper; no new fixture layer.

### Details

- Existing `TestDlqLoopRecording` and `TestAuthzSweepHealth` classes are untouched.

## Compatibility considerations

- Plan AC-4 requires the pre-existing assertions to pass unchanged; any change to those assertions is a defect signal, not a fix.

## Security considerations

- N/A: tests only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py -q`
- `uv run python tools/check_docs_consistency.py --domain eventbus` after document 15 lands.

## Completion criteria

- AC-4: every new signal has warning and critical coverage; readiness flips only on the two critical families.

## Out of Scope

- Signal implementation (document 08) and threshold definitions (documents 02-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-110446 | 20261129-110446 | Implemented and validated 2026-11-29: test_eventbus_replay_floor.py (12 tests) and test_eventbus_health.py signal class (18 new tests); targeted suites plus full tests/eventbus (614 passed) and ruff/mypy gates. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-110446 | 20261129-110446 | Implemented and validated 2026-11-29: test_eventbus_replay_floor.py (12 tests) and test_eventbus_health.py signal class (18 new tests); targeted suites plus full tests/eventbus (614 passed) and ruff/mypy gates. |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `tests/eventbus/test_eventbus_health.py`
