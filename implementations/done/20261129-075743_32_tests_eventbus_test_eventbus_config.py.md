## Goal

Add default-value and validation coverage for the new retention configuration fields (REQ-004;
AC-4, AC-8).

## Scope
**Release unit**: retention-core

- Updates `tests/eventbus/test_eventbus_config.py` (Plan row 32).

## Assumptions

- Document 02 adds the fields to `scripts/eventbus/config.py` and document 03 adds the matching keys
  to `config/eventbus.toml` before this row runs.
- The module's existing pattern is one small function per field or rule (for example
  `test_replay_batch_size_default_is_1000` at `:389` and `test_cross_field_backlog_health_threshold_exceeds_maxsize`
  at `:461`), with a scratch TOML written through `load_config` when key rejection is under test.

## Design decisions

- Mirror the established per-field pattern rather than introducing a parametrized table: the module's
  readability comes from one named test per rule, and the failure message names the field.
- Test both halves of each warning/critical pair: positivity and the strict warning-below-critical
  ordering, because the health route (document 08) reads the pair as an ordered pair.

## Alternatives considered

- A single parametrized test over all new fields — rejected: it hides which rule failed and diverges
  from the module's existing per-field convention.

## Implementation
### Target file
`tests/eventbus/test_eventbus_config.py`

### Procedure

- Add default-value tests asserting each new field's documented default, including
  `test_retention_enabled_default_is_false` (new), following `test_replay_batch_size_default_is_1000` (`:389`).
- Add invalid-value tests: zero or negative interval, zero or negative size thresholds, and a
  non-numeric value, each expecting `ValueError`, following `test_invalid_max_retry_zero` (`:39`) and
  `test_load_config_rejects_wrong_type` (`:263`).
- Add cross-field tests for the direction-aware pair rules from document 02: each high-water pair
  (db size, WAL size, purge lag) raises when warning equals or exceeds critical; the
  `retention_free_disk_*` pair raises when warning equals or falls below critical. Follow
  `test_slow_consumer_threshold_equal_to_maxsize_raises` (`:329`).
- Add a `load_config` test proving the new keys in `config/eventbus.toml` are accepted, following
  `test_load_config_accepts_new_optional_keys` (`:241`), and one proving a mistyped retention key is
  rejected, following `test_load_config_rejects_unknown_key` (`:207`).

### Method

- Add module-level test functions at the end of the existing retention-adjacent group; reuse the
  scratch-config helper the existing `tmp_path` tests use.

### Details

- The disabled-by-default test must assert the flag is false with no retention key present in the
  scratch TOML, so a default-config deployment cannot purge.
- Field names and defaults are defined by document 02; this row asserts them, it does not define them.

## Compatibility considerations

- Existing tests must stay untouched: this row only adds coverage, and the Plan requires existing
  config assertions to keep passing (AC-8).

## Security considerations

- N/A: test module. The disabled-by-default assertion is the safety property that keeps a
  mis-deployed config from enabling purge.

## Rollback considerations

- N/A: revert the commit together with document 02.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_config.py -q`
- `uv run pytest tests/eventbus/test_eventbus_health.py -q`
- `uv run ruff format tests/eventbus && uv run ruff check tests/eventbus && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`

## Completion criteria

- AC-4 and AC-8: every new field has a default-value test, every validation rule has a rejection
  test, and the whole `tests/eventbus/test_eventbus_config.py` module passes with its pre-existing
  assertions unchanged.

## Out of Scope

- The field definitions and validation implementation (document 02) and the health-level behavior
  (document 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the default, invalid-value, and cross-field tests for the retention fields | Completed | 20261129-112444 | 20261129-112444 | Implemented and validated 2026-11-29: 13 new retention config tests; config+health suites 100 passed; ruff/mypy gates clean. |
| 2 | Run the validation commands in Validation plan (`rules/toolchain.md`) | Completed | 20261129-112444 | 20261129-112444 | Implemented and validated 2026-11-29: 13 new retention config tests; config+health suites 100 passed; ruff/mypy gates clean. |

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
- **Requirement ID**: `REQ-004` (capacity and retention signals with warning and critical levels)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `tests/eventbus/test_eventbus_config.py`
