# Test and document the stale-skip artifact disposition

## Priority
Low

## Summary

When the in-transaction stale guard aborts an HTTP replace, `commit_url_group` still routes the group's chunk files to `registered/` and the journal records them as `moved` — the ragrev016 plan's REQ-003 behavior — but no test asserts the artifact side, and the routing documentation never states the disposition.

## Background

`scripts/rag/ingestion/transaction_commit.py` `TransactionManager.commit` returns `CommitResult.aborted_stale`; `scripts/rag/ingestion/ingester.py` `commit_url_group` routes `prepared_paths` before returning, and `ingest_url_group`'s `aborted_stale` branch returns `IngestUrlResult.skip`. This matches `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` REQ-003 ("routes the chunk files like the existing already-registered skip"), so the behavior is intentional; the freshness tests assert only the commit-level `aborted_stale` tuple, and `test_ingester.py` pins only the selection-side rule. `docs/21_rag/rag_02_04` lists routing statuses without naming this case, and `rag_02_06` states the stale-skip rule at the DB level only.

## Problem

An operator auditing `registered/` against the DB finds artifacts whose chunks were never inserted, indistinguishable from genuinely ingested ones; a run that discarded a generation reports a plain skip and exit code 0.

## Reason for Change

A frozen plan's acceptance criterion (AC-3) is unverified, and shipped operator-visible artifact behavior should be documented where operators read routing semantics.

## Implementation Intent

Add the missing AC-3 test (stale HTTP group → assert destination, journal status, and summary counters) and document the disposition in `rag_02_04` next to the existing status list. Only if the owner judges the audit ambiguity real, introduce a distinct `RoutingStatus` value instead of reusing `moved`.

## Target Files or Areas

- `tests/rag/ingestion/test_ingester.py` (or the freshness test module)
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
- `scripts/rag/ingestion/file_routing.py` (only under the distinct-status route)

## Required Changes

- AC-3 test exists and passes.
- `rag_02_04` names the stale-skip disposition.

## Constraints

- The REQ-003 behavior itself is settled (ragrev016); do not change artifact routing without the owner's distinct-status decision.
- `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md`'s Execution Status table still reads In Progress/Pending — closing the record is a side action of landing this test.

## Acceptance Criteria

- A test pins destination, journal status, and summary counters for the stale-abort path.

## Testing Expectations

Targeted pytest on the ingester/freshness test modules. No full-suite run.

## Documentation Impact

`rag_02_04` gains the stale-skip disposition sentence.

## Out of Scope

The stale-guard semantics themselves (settled); summary counter naming beyond this case.

## Dependencies

- `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` — REQ-003/AC-3 origin.

## Unresolved Questions

- Whether operators treat `registered/` as an audit of DB state or only consumed-artifact storage — decides document-only vs distinct-status (`Needs confirmation`, owner decision).

## AI Implementation Instruction

Test-plus-docs by default; distinct `RoutingStatus` only with an explicit owner decision recorded in this issue.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-043852
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
