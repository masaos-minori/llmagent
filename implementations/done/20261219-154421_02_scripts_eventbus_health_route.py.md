## Goal

Classify `lock_wait_high` and `query_duration_high` from the windowed average with the first-read
rule, while the reason strings, the response schema, the 503 and readiness semantics, the
thresholds, and the `metrics` keys stay unchanged (`REQ-004`, `REQ-005`).

## Scope
**Release unit**: window-semantics-contract

- In scope: `scripts/eventbus/health_route.py` — the import line, the two window reads, the two
  classification guards, and the two `metrics` value expressions.
- Out of scope: `scripts/eventbus/route_helpers.py` (row 1); the tests (rows 3, 4, 5); the docs and
  the manifest (rows 6, 7, 8); the other degraded reasons.

## Assumptions

- `get_window_avg` (new, row 1) returns `float | None`, where `None` means no window value, so the
  endpoint must not compare `None` against a threshold.
- The first read reports `0.0` in the `metrics` fields, which keeps the existing assertions at
  `tests/eventbus/test_eventbus_health.py` line 426 green (`AC-005`).
- The classification block is not refactored: the two guards are the only change, so `health_check`
  (`scripts/eventbus/health_route.py` line 134) keeps its recorded `E(39)` radon rank. The Plan's
  predictable-fallout cell named the function health_route_check; corrected in the Plan to
  `health_check` at line 134. Corrected in the execution cycle: the two `is not None` guards add
  boolean-operator complexity, so `radon cc` now reports `health_check` at `F (43)`, not `E (39)`.
  There is no recorded radon baseline for this module (`tools/` has no radon baseline file, and
  `run_refactor_validation.py`'s grade gate applies only to files under refactor), so the rank move
  is a recorded deviation, not a gate failure. Any spelling of the first-read guard adds complexity,
  so the rank cannot be kept at `E (39)` without refactoring the block, which this row excludes.

## Design decisions

- Report the value the endpoint used for classification in the `metrics` fields, so the response
  stays self-consistent; the value's meaning changes from lifetime to window while the keys and
  types stay (`REQ-004`).
- Express the no-window case with `or 0.0` in the `metrics` block rather than introducing a
  separate reporting variable, which keeps each changed line inside the 88-character limit.

## Alternatives considered

- Deferring the first read: rejected in Plan Decision D2, it would change the response contract for
  no operational gain.

## Implementation
### Target file
`scripts/eventbus/health_route.py`

### Procedure
1. Line 30: replace the imported lifetime-average helper name with `get_window_avg` (new, row 1).
2. Lines 184-185: read the window values; keep line 186 (`lock_contention_total`) unchanged.
3. Lines 192-195: add the `is not None` guard before each threshold comparison.
4. Lines 353-354: map no-window to `0.0`; keys line 352 and line 355 unchanged.

### Method
```python
    lock_wait_avg = get_window_avg(_db_lock_wait_time)
    query_dur_avg = get_window_avg(_db_query_duration)
    lock_contention_total = get_counter_value(_db_lock_contention)
```
```python
    if lock_wait_avg is not None and lock_wait_avg > 0.01:
        capacity_degraded_reasons.append("lock_wait_high")
    if query_dur_avg is not None and query_dur_avg > 0.05:
        capacity_degraded_reasons.append("query_duration_high")
```
```python
                "lock_wait_avg_seconds": round(lock_wait_avg or 0.0, 6),
                "query_duration_avg_seconds": round(query_dur_avg or 0.0, 6),
```

### Details
- Keep the `# Database-lock contention metrics` comment at `scripts/eventbus/health_route.py` line
  183 and the comment block at lines 199-202 that explains the 503 outside liveness and readiness.
- The thresholds stay as literals in this file: `config/eventbus.toml` and `scripts/eventbus/config.py`
  hold no window or threshold key, so no configuration change is needed.

## Compatibility considerations

- `scripts/eventbus/health_route.py` line 73 (`is_ready`) and the tier semantics are untouched, so a
  capacity-only reason is still 503 with readiness true (ADR-006 INV-22).
- `tests/eventbus/test_eventbus_health.py` line 392 asserts the `metrics` keys and lines 405-426 assert
  the `0.0` degradation values; both keep passing because the first read reports `0.0` (`AC-005`).
- `tests/deploy/test_setup_services_eventbus.py` uses the two reason strings only as mock JSON text
  (lines 36, 53), so it needs no change.

## Security considerations

N/A: no external input; in-process reads only, no database access and no lock in the changed path
(`REQ-007`).

## Rollback considerations

Revert the commit together with rows 1, 6, 7, and 8, the release unit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_health.py -q` — burst-then-quiet returns 200 without
  the two reasons; sustained above-threshold observations return 503 with the matching reason within
  one window (`AC-003`, `AC-004`); the existing tests pass unchanged (`AC-005`).
- `uv run ruff format --check scripts/eventbus/health_route.py`, `uv run ruff check
  scripts/eventbus/health_route.py`, `uv run mypy scripts/eventbus/health_route.py` — clean
  (`AC-007`).
- `uv run lint-imports` — 10 contracts kept, 0 broken (`AC-007`).
- `uv run python tools/check_module_size.py` — 13815 B against the 32768 B gate.
- `uv run python tools/check_docstrings.py` — read-only check after touching `scripts/`.
- `uv run python tools/generate_reference_table.py --check` — no drift once the manifest and the
  block are regenerated by rows 7 and 8 (`AC-009`).
- New-line coverage reaches 90 percent against the recorded 98.08 percent baseline (`AC-010`).

## Completion criteria

- `AC-003`, `AC-004`: the two directions are proven through the endpoint by row 4.
- `AC-005`, `AC-007`, `AC-009`: existing assertions, lint and type checks, and the generated-block
  check stay green.
- `AC-011`: no database access, no lock, no mutex in the changed path, and the read cost stays in
  the same order as today.

## Out of Scope

- The helper implementation (row 1); the tests (rows 3, 4, 5); the documentation and the manifest
  (rows 6, 7, 8); any window-length configuration (`UNK-01`); exposing the window as a metric
  (`UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Switch the two capacity reasons to the windowed average with the first-read rule | Completed | 2026-12-19 | 2026-12-19 | `REQ-004`, `REQ-005`; import line 30, reads 184-185, guards 192-195, `metrics` 353-354; all four changed lines under 88 chars |
| 2 | Add or update tests per Validation plan | N/A | — | 2026-12-19 | the tests are row 4's own document; the existing 45 tests in `tests/eventbus/test_eventbus_health.py` pass unchanged, which is `AC-005` |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff format/check clean; `mypy` clean; `lint-imports` 10 kept 0 broken; module size OK; `check_docstrings.py` OK; radon `F (43)` (deviation, see Assumptions); `generate_reference_table.py --check` deferred to rows 7-8 regeneration |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 2026-12-19 | rows 6, 7, 8 hold the documentation |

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
- **Requirement ID**: `REQ-004`, `REQ-005` (classify the two capacity reasons from the window with the first-read rule; the reason strings, schema, status codes, and readiness semantics stay unchanged)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `scripts/eventbus/health_route.py`
