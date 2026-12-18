## Goal
- Add `format_iso_utc(value)` (new) as the single owner of the `YYYY-MM-DDTHH:MM:SSZ` format and route `now_iso()` through it (`REQ-001`, `REQ-002`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new function and `now_iso()`'s body and docstring. `now_iso_raw()` and `parse_iso_utc()` stay; the module stays stdlib-only (plus its existing imports).

## Assumptions
- Execution order across this Plan's procedures: 02 first (its companion tests are written first and run red against the missing helper, then the helper is added and they go green), then 03, 04 (workflow package), then 05, 06; one commit. The flowrev002 Plan (attempt and lease merge) follows this one so the relocated `lease_expires_from()` already uses the helper.
- Step 3a re-run at HEAD: the four literal sites and `now_iso()` are unchanged; the session summary line is now at `session_persister.py` line 405 (the Plan said 410); locate by content. Overlap judgments (Step 2): the flowrev001, 002, 003, 006, 010, 012 and other workflow Plans edit other functions of `attempt_ops.py` and `state_store.py`; compatible, locate by content.
- Owner decision recorded as recommendation taken: naive datetimes raise `ValueError` (the callers all hold aware datetimes); a non-UTC aware value is converted with `astimezone(UTC)`.

## Design decisions
- Fractional seconds are truncated by the format, exactly as `strftime` does today, so every produced string is byte-identical.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/shared/json_utils.py`

### Procedure
1. Write the companion tests first and run them red. 2. Add the function. 3. Make `now_iso()` call it. 4. Run the shared tests.

### Method
- Add `format_iso_utc(value: datetime) -> str`: raise `ValueError` when `value.tzinfo is None`; return `value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")`.
- `now_iso()` returns `format_iso_utc(datetime.now(UTC))` (new); update its docstring to name the helper as the format owner.

### Details
- `rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/shared` shows the one literal inside the new function.
- Red run recorded at execution: collection-time `ImportError: cannot import name 'format_iso_utc'`; 178 tests passed after the helper was added.
- AC-6 mutation check run at execution: with the body replaced by `value.astimezone(UTC).isoformat()`, 4 tests in `TestFormatIsoUtc` failed (including the exact-string test); the body was restored and the file re-run green.
- Step 5 documentation: `docs/00_index.md` maps neither `scripts/shared/json_utils.py` nor `tests/shared/test_json_utils.py`, and `rg -l "json_utils|now_iso" docs/40_shared` still finds nothing, so no `docs/` change was made; `tools/generate_reference_table.py --check` passes.

### Companion test files
- `tests/shared/test_json_utils.py`
  - Procedure: add `TestFormatIsoUtc` (new): an exact-string test, the round trips `format_iso_utc(parse_iso_utc(x)) == x` and `parse_iso_utc(format_iso_utc(dt)) == dt` at second precision, equality of `now_iso()` and `format_iso_utc()` (new) at a frozen instant, truncation of fractional seconds, a non-UTC aware input, and rejection of a naive datetime; import `format_iso_utc` (new) next to `now_iso`.
  - Validation: `uv run pytest tests/shared/test_json_utils.py -q` red before the helper exists and green after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_json_utils.py tests/agent/workflow tests/agent/test_session_persister.py tests/agent/test_diagnostic_store.py -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The helper exists, `now_iso()` output is unchanged and the pins pass (`REQ-001`, `REQ-002`, `REQ-007`).

## Out of Scope
- `now_iso_raw()`; the rag and eventbus literals; DDL defaults.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the companion tests first and run them red | Completed | 20261218-122432 | 20261218-122432 | Red recorded at collection: ImportError for format_iso_utc. Green after Step 2: 178 passed. |
| 2 | Add `format_iso_utc` (new) and route `now_iso()` through it | Completed | 20261218-122432 | 20261218-122432 | format_iso_utc() added; now_iso() routed through it. AC-6 mutation check observed failing then restored. |
| 3 | Run the shared tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-122432 | 20261218-122432 | Targeted run 178 passed; full sequence run once for the Plan batch, all gates pass, lint-imports 10 kept / 0 broken. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-007`
- **Source issue**: issues/20261214-135105_flowrev005_own-iso-timestamp-format.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202059_flowrev005_own-iso-timestamp-format.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191618
- **Related target files**: `scripts/shared/json_utils.py`, `tests/shared/test_json_utils.py`