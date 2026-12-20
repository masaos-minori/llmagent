# Pre-check freshness before paying embedding cost on replace candidates

## Priority
Low

## Summary

`ingest_url_group` embeds the whole group before the in-transaction stale guard can discard it, and the aborted branch returns before `log_ingestion_result`, so the discarded group's embedding counts never reach the log line or run summary: embedding spend for discarded generations is unmeasurable and unattributable.

## Background

`scripts/rag/ingestion/ingester.py` `ingest_url_group` order: `DocumentStore.decide_existing_document` → `ChunkFactory.prepare` (which embeds, with `embed_workers` threads and `EmbeddingService.get_embedding` retries) → `commit_url_group` → `aborted_stale` → `IngestUrlResult.skip` — the skip returns before `log_ingestion_result`, so `n_embed_failed` and per-group counts never reach the log line or `_build_summary`, and `chunks_skipped` mixes "already registered" with "embedded then discarded". `scripts/rag/ingestion/etag_manager.py` already exposes a cheap `is_stale_incoming` backed by the single `read_stored_freshness` SELECT. `plans/done/20261219-162036_embedw001_benchmark-embedding-worker-count.md` is finalizing `embed_workers` tuning that this blind spot weakens.

## Problem

Embedding API spend for discarded generations is invisible in both the log line and the summary, so cost accounting cannot be verified and worker-count tuning runs without a measured discard cost.

## Reason for Change

The cheap freshness read already exists; paying the expensive step before the cheap check inverts the ordering the stale-guard design implies.

## Implementation Intent

Run the `is_stale_incoming` pre-check before `ChunkFactory.prepare` for replace candidates while keeping the in-transaction guard as the race-safe authority; at minimum, emit the group's embedding counts on the abort path so the summary accounts for them.

## Target Files or Areas

- `scripts/rag/ingestion/ingester.py` (`ingest_url_group`, `_build_summary`, `log_ingestion_result`)
- `scripts/rag/ingestion/etag_manager.py` (`is_stale_incoming`, reference)
- `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_ingestion_freshness.py`

## Required Changes

- Pre-check skip path produces no embedding calls (asserted), or the abort path reports embedding counts.
- Summary distinguishes "discarded after embedding" from "already registered".

## Constraints

- The in-transaction guard remains the authority; the pre-check is an optimization, not a replacement (race window documented).
- The freshness single-SELECT invariant (ingestrev003 landed, counting test) must not regress into two reads per decision.

## Acceptance Criteria

- A test shows a pre-check-skipped group performs zero embedding calls, or the abort path's counts appear in the summary.

## Testing Expectations

Targeted pytest on the summary/freshness test modules. No full-suite run.

## Documentation Impact

`rag_02_06` (stale-skip rule) may need one sentence on the pre-check ordering.

## Out of Scope

Embedding retry/worker tuning itself (embedw001); transaction guard semantics.

## Dependencies

- `plans/done/20261219-162036_embedw001_benchmark-embedding-worker-count.md` (in progress) — the tuning work this feeds; the counter-minimum route may fold into it.

## Unresolved Questions

- Fold the counter-emit minimum into embedw001 or land it separately (`Needs confirmation`, owner sequencing).

## AI Implementation Instruction

Pre-check at the ingest_url_group level using the existing `read_stored_freshness`; keep the guard untouched.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-043853
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/etag_manager.py`
