# ETagManager.update is unreachable in production while the live skip guard has no direct test

## Priority
Medium

## Summary
`ETagManager.update()` and its two private helpers are exercised only by tests: no production
call site invokes them. Meanwhile the freshness guard the ingester actually uses,
`ETagManager.is_stale_incoming`, has no test that calls it directly. Either retire the dead
write path and move its nine tests onto the live API, or declare the write path an intentional
public API and give it a consumer.

## Background
`issues/done/20261106-073538_raging002_etag-updated-before-reingestion.md` moved the freshness
decision into `TransactionManager.commit`'s replace branch; its own text records that the
previous guard "is no longer called on the replace path; the guard moves to
`ETagManager.resolve_incoming`" (line 107). `issues/done/20261106-073538_raging008_etagmanager-stale-log-error.md`
then fixed a log line inside `update()`'s skip branch, and
`issues/done/20260930-135010_etagexc01_etagmanager-_is_stale_update-exception-type-distinction-unresolved.md`
split the exception types while leaving "Callers of `ETagManager`/`_is_stale_update()`: Unknown —
requires a caller search" open. This issue is that caller search, completed against the current
source.

Current callers, verified 2026-12-14:

- Production: `scripts/rag/ingestion/transaction_commit.py:69` (`is_stale_incoming`) and
  `scripts/rag/ingestion/transaction_commit.py:82` (`resolve_incoming`). No production call of
  `update()`.
- Tests: `tests/rag/ingestion/test_ingester_etag_guard.py:32,50,62,67,81,92,105,112` call
  `update()`; its module docstring (line 2) states the file tests "`ETagManager.update()`
  stale-guard logic".
- `tests/rag/ingestion/test_ingestion_freshness.py:710` adds a second guard test class
  described as "`resolve_incoming` unit tests mirroring `test_ingester_etag_guard.py` guard
  cases", so the same guard matrix is maintained twice.

## Problem
`ETagManager` carries a write path that the ingestion pipeline never executes:

- `update()` (`scripts/rag/ingestion/etag_manager.py:31-57`) — no production caller.
- `_update_with_freshness()` (`:165-175`, the module's only `UPDATE documents` statement) —
  reachable only from `update()` at `:56`.
- `_log_updated()` (`:177-183`) — reachable only from `update()` at `:57`.

The consequence is inverted coverage: the unreachable API has nine dedicated tests, while
`is_stale_incoming()` (`:83-98`), which decides whether a stale recrawl is skipped inside the
commit transaction (`transaction_commit.py:66-73`), is referenced by no test at all. A
regression in the live guard's tri-state collapse (`_incoming_decision` returning `None` for
the both-None case, `:100-115`) would not be caught by a direct unit test.

## Reason for Change
- The dead cluster keeps a second, unexercised freshness write path alive; the freshness values
  the pipeline persists now come from `resolve_incoming` plus the `INSERT` at
  `document_persistence.py`, so the `UPDATE` statement can drift from the persisted contract
  without any test noticing.
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:53` documents `update()`'s
  both-`etag`/`last_modified`-absent behavior for a method no run reaches, which keeps the
  documentation attached to the wrong API.
- The mirrored guard test classes double the maintenance cost of one rule.

## Implementation Intent
Two mutually exclusive outcomes; pick one before implementing:

- Option A (retire): delete `update()`, `_update_with_freshness()`, and `_log_updated()`, rename
  `tests/rag/ingestion/test_ingester_etag_guard.py` to cover `is_stale_incoming` and
  `resolve_incoming`, and merge the mirrored class in `test_ingestion_freshness.py` into it so
  the guard matrix exists once.
- Option B (keep and wire): keep the write API, add a direct test for `is_stale_incoming`, and
  document why a separate freshness-write entry point exists even though the ingestion path
  does not use it.

Option A also removes the only `UPDATE documents` statement from the module; confirm with
`scripts/db/` owners that no other component expects `ETagManager` to write.

## Target Files or Areas
- `scripts/rag/ingestion/etag_manager.py`
- `scripts/rag/ingestion/transaction_commit.py`
- `tests/rag/ingestion/test_ingester_etag_guard.py`
- `tests/rag/ingestion/test_ingestion_freshness.py`
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

## Required Changes
- Record the verified caller set (production: `is_stale_incoming`, `resolve_incoming`) in the
  `ETagManager` class docstring.
- Under Option A: delete `update()`, `_update_with_freshness()`, `_log_updated()` and retarget
  the guard tests; under Option B: add a direct `is_stale_incoming` test set and an explicit
  statement of the write API's intended consumer.
- Add at least one test that asserts the commit-level skip decision end to end
  (`transaction_commit.py:66-73` returns the skip result for a stale HTTP payload).
- Remove the duplicated guard matrix so one test class owns the guard contract.

## Constraints
- `_incoming_decision`, `resolve_incoming`, and `is_stale_incoming` behavior must not change:
  the validation contract (`ValueError` for empty `new_fetched_at`,
  `InvalidIncomingTimestampError`, `InvalidStoredTimestampError`) is documented in
  `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:42-51` and was decided by
  `issues/done/20260930-135010_etagexc01_...md`; do not re-open the exception design here.
- The exception types `InvalidIncomingTimestampError` and `InvalidStoredTimestampError` must
  remain exported if any remaining path raises them.
- Do not change the transaction boundary in `TransactionManager.commit`.
- Test reorganization must not reduce assertions currently made about stale, equal, naive, and
  malformed timestamps.

## Acceptance Criteria
- `rg "ETagManager" scripts` shows no call to `update()`, or the class docstring names the
  production consumer that was added.
- `is_stale_incoming` has at least one direct unit test asserting all three tri-state outcomes.
- Exactly one test class owns the freshness-guard matrix.
- `uv run pytest tests/rag/ingestion -q` passes; `uv run ruff check` and `uv run mypy` stay clean.

## Testing Expectations
- Regression coverage for the commit skip path: a stale incoming HTTP payload is skipped and the
  stored row is unchanged; a fresh payload replaces it; both-`None` payloads with a stored row
  keep the stored values.
- Mutation check: flipping `_incoming_decision`'s `new_dt < stored_dt` comparison
  (`etag_manager.py:150`) must fail at least one test after the reorganization.
- Keep `tests/rag/ingestion/test_ingestion_freshness.py` freshness assertions intact.

## Documentation Impact
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: describe the guard in
  terms of the API the ingestion path actually calls, and remove the `update()`-specific
  paragraph if Option A is taken.
- Record the decision (retired vs intentional API) in the same file's supporting-components
  notes. If Option B is chosen, add a Needs-Confirmation entry for the intended consumer.
- No config or logging documentation changes required.

## Out of Scope
- `DocumentManager.handle_existing_document`'s own freshness query — tracked in
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- The timestamp parsing rules and the exception-type design settled by
  `issues/done/20260930-135010_etagexc01_etagmanager-_is_stale_update-exception-type-distinction-unresolved.md`.
- `scripts/db/` freshness columns, triggers, or `RagConsistencyReport` rules.
- The crawler side of freshness (`http_fetcher.py`, `crawl_persister.py`) — crawler review batch.

## Dependencies
- Depends on no other open issue; it closes the open caller question left by
  `issues/done/20260930-135010_etagexc01_etagmanager-_is_stale_update-exception-type-distinction-unresolved.md`.
- Sequence before `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` if both
  touch freshness reads, so the read consolidation does not have to cover a path this issue
  may delete.

## Unresolved Questions
- 不明: was `update()` intentionally kept as a public freshness-write API for future callers
  (for example a repair or backfill tool), or is it leftover from before the raging002 move?
- 不明: under Option A, is removing the module's only `UPDATE documents` statement acceptable
  to the `scripts/db/` owner, given that freshness now lands through the replace-and-insert
  path?

## AI Implementation Instruction
Verify the caller set again before deleting anything: production callers of `ETagManager` are
`transaction_commit.py:69` and `:82` only. Do not alter guard semantics or exception types. Keep
the guard matrix in one test class, and make sure `is_stale_incoming` ends the change with direct
coverage.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) → `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215046
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `scripts/rag/ingestion/transaction_commit.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
