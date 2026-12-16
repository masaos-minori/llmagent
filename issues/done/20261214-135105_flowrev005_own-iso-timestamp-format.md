# Format UTC workflow timestamps through one shared helper

## Priority
Medium

## Summary
`shared/json_utils.now_iso()` exists specifically so the `YYYY-MM-DDTHH:MM:SSZ` format "cannot drift across the codebase", but it only formats *now*. Sites that need the same format applied to a computed datetime re-implement the literal: `attempt_ops.lease_expires_from()` and `StateStore.purge_finished_workflow_events()` in the workflow package, and `session_persister.py` in the persistence path. Add the missing formatter (`aware datetime -> Z string`), make `now_iso()` call it, and repoint those call sites.

## Background
- `scripts/shared/json_utils.py:45-51`: `now_iso()` documents itself as a "Wrapper around `datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")` that centralizes the format so it cannot drift across the codebase", and `now_iso_raw()` (lines 54-60) does the same for the `isoformat()` shape. `parse_iso_utc()` (line 64) is the matching parser. There is no helper that formats a datetime the caller already holds.
- `scripts/agent/workflow/attempt_ops.py:31-38` `lease_expires_from(started_at, lease_duration_sec)`: `expires = parse_iso_utc(started_at) + timedelta(seconds=lease_duration_sec)`, then `return expires.strftime("%Y-%m-%dT%H:%M:%SZ")`. Its own docstring promises "The result uses the same ``Z`` format as ``started_at`` so both values round-trip through :func:`parse_iso_utc`" - a contract maintained by hand-copying the literal that `parse_iso_utc` parses.
- `scripts/agent/workflow/state_store.py:378-380` `purge_finished_workflow_events()`: `cutoff = (datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC)).strftime("%Y-%m-%dT%H:%M:%SZ")`, with the docstring note that the cutoff "is computed in the same UTC ISO Z form the tasks table stores, so the ``updated_at <`` comparison is same-format lexicographic". The retention comparison's correctness depends on that literal matching what `task_ops` writes through `now_iso`.
- `scripts/agent/session_persister.py:410` (the first draft said line 321; verified 2026-12-16): `"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())` - a third spelling of the same instant using `time.strftime`/`time.gmtime` instead of `datetime`/`UTC`.
- A fourth agent-package site the first draft missed: `scripts/agent/diagnostic_store.py:105-108` computes a retention cutoff as `(datetime.now(UTC) - timedelta(days=retention_days)).strftime("%Y-%m-%dT%H:%M:%SZ")` (the literal sits on its own continuation line), the same offset-a-datetime shape as `purge_finished_workflow_events()`.
- The same literal also appears in two other packages: `scripts/rag/ingestion/orchestrator.py:313` and `scripts/rag/ingestion/crawl_persister.py:162` (both `datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")`), and `scripts/eventbus/json_utils.py:23` re-implements `now_iso` itself rather than importing the shared one.
- `scripts/db/schema_sql.py` stores `created_at DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))` for the sessions tables, i.e. the format is also fixed in DDL.
(Explicit in code, Confidence: High.)

## Problem
The centralization claim in `now_iso()` is only true for the no-argument case. Every site that offsets a timestamp - a lease deadline, a retention cutoff - re-derives the format, and two of those sites are compared against stored strings rather than parsed values: a lease deadline that gained a fractional second or a `+00:00` suffix would still round-trip through `parse_iso_utc`, but a retention cutoff in a different shape would silently compare wrong against `tasks.updated_at` (lexicographic comparison, no parse step). `session_persister.py` shows the drift already happening in spelling (`time.strftime` vs `datetime.strftime`), which is the exact failure mode `now_iso()` was written to prevent.

## Reason for Change
The workflow package is where the format is load-bearing for correctness (lease expiry and retention cutoff), and `flowrev002` is about to move `lease_expires_from()` between modules. Fixing the format ownership before that move means the relocation carries the corrected helper instead of another copy.

## Implementation Intent
Add to `scripts/shared/json_utils.py`:

```
def format_iso_utc(value: datetime) -> str:
    """Format an aware datetime as YYYY-MM-DDTHH:MM:SSZ (the DDL-compatible form)."""
```

`now_iso()` becomes `format_iso_utc(datetime.now(UTC))`. `lease_expires_from()` returns `format_iso_utc(expires)`; `purge_finished_workflow_events()` computes `format_iso_utc(datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC))`; `session_persister.py:410` uses `format_iso_utc(datetime.now(UTC))` instead of `time.strftime(..., time.gmtime())`; `diagnostic_store.py:105-108` computes its cutoff through `format_iso_utc(...)`. Keep output byte-identical at every site.

## Target Files or Areas
- `scripts/shared/json_utils.py`
- `scripts/agent/workflow/attempt_ops.py`
- `scripts/agent/workflow/state_store.py`
- `scripts/agent/session_persister.py` (line 410 only)
- `scripts/agent/diagnostic_store.py` (lines 105-108 only)
- `tests/shared/test_json_utils.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_state_store.py`

## Required Changes
- Add `format_iso_utc()` and route `now_iso()` through it.
- Replace the two workflow literals and the `session_persister.py` literal with helper calls.
- Keep every produced string byte-identical.
- Add a test asserting `format_iso_utc(parse_iso_utc(x)) == x` for a stored timestamp, so the round-trip contract is pinned rather than described.

## Constraints
- Output must not change: `lease_expires_at`, `tasks.updated_at`, and the persisted summary `timestamp` values stay the same strings. Existing rows stay comparable.
- `format_iso_utc()` must reject naive datetimes (raise) rather than silently formatting them, matching the package's existing "no host-local time anywhere" rule (`_classify_running_attempts()` docstring, AC-2).
- `shared-is-leaf` contract: the helper may not import from `agent`, `rag`, `db`, or `mcp_servers`.
- Do not touch `scripts/eventbus/json_utils.py` or the two `scripts/rag/ingestion/` sites in this issue; their packages have their own batches.
- `scripts/db/schema_sql.py` DDL stays as it is.

## Acceptance Criteria
- `rg -F '%Y-%m-%dT%H:%M:%SZ' scripts/agent` returns no match. (The first draft's single-line pattern `strftime\("%Y-...` could not match `state_store.py:379` or `diagnostic_store.py:107`, where the literal is on its own line, so it would have passed while those sites were unfixed.)
- `now_iso()` and `format_iso_utc()` produce identical strings, and `parse_iso_utc(format_iso_utc(dt)) == dt` for aware UTC datetimes is asserted by a test.
- Lease behavior is unchanged: `tests/agent/workflow/test_stale_recovery_lease.py` passes unmodified.
- Retention purge still deletes the same rows: the retention tests in `tests/agent/workflow/test_state_store.py` (lines 447-472) pass unmodified.
- `uv run python tools/check_module_size.py` and `PYTHONPATH=scripts uv run lint-imports` stay green.

## Testing Expectations
- Write the round-trip test first, then refactor.
- Run `uv run pytest tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_state_store.py` and `uv run pytest tests/shared/test_json_utils.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: change the helper's format to `isoformat()` and confirm both the lease tests and the retention test fail.
- `uv run mypy scripts/shared scripts/agent/workflow` and `uv run ruff check scripts/shared scripts/agent/workflow`.

## Documentation Impact
Update required only if a doc quotes the helper set of `shared/json_utils`: add `format_iso_utc()` to the shared helper reference under `docs/40_shared/` if that reference lists `now_iso()` today. `docs/41_db/db_02_architecture_and_schema-schema-reference.md` and `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` describe the `Z` format as the stored form and stay correct; no wording change unless a doc names `lease_expires_from` as the format owner.

## Out of Scope
- The two `scripts/rag/ingestion/` literals and `scripts/eventbus/json_utils.py`'s private `now_iso` (filed by their own domain batches).
- Making the retention cutoff compare parsed datetimes instead of strings.
- Changing any stored timestamp format or the DDL defaults.
- Consolidating `now_iso_raw()` and its callers.

## Dependencies
- Sequence before `issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md` so the relocated `lease_expires_from()` already uses the shared helper.
- Independent of `issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md` and the session issues; the `session_persister.py:321` line is outside their target ranges.

## Unresolved Questions
- Needs confirmation: whether `scripts/eventbus/json_utils.py` duplicating `now_iso()` is deliberate isolation or drift. The `.importlinter` `eventbus-is-isolated` contract allows `eventbus -> shared`, so importing the shared helper looks legal, but no doc states whether EventBus is intended to be self-contained. `不明`.
- Needs confirmation: whether `session_persister.py`'s `time.strftime(..., time.gmtime())` spelling is required by the artifact reader that consumes that `timestamp` field (`tools/check_contract_drift.py` artifact-pair checks map writer payload keys to reader key sets; value format compatibility was not verified here).

## AI Implementation Instruction
Add one formatter, route `now_iso()` and the three agent-package sites through it, and prove output equality with a round-trip test written before the refactor. Do not touch the rag or eventbus sites.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135105
- **Related target files**: `scripts/shared/json_utils.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/session_persister.py`, `tests/agent/workflow/test_stale_recovery_lease.py`
