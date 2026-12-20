# Map caught exceptions to IngestionFailureReason instead of raw messages

## Priority
Medium

## Summary

Per-chunk failures write raw exception text into the `failure_reason` field of failure sidecars, the routing journal, and `RoutingResult`, and the partial-embedding branch injects the non-enum literal `"embedding_partial_failure"`. The operator-visible reason vocabulary is therefore unbounded, and a reason the pipeline itself produced can trigger the `Unknown ingest failure reason` warning.

## Background

`scripts/rag/ingestion/embedding.py` `ChunkFactory.prepare`: `failed_paths.append((path, str(e)))`. `scripts/rag/ingestion/ingester.py` `ingest_url_group`: the partial-embedding branch tags paths with the literal `"embedding_partial_failure"`; typed reasons flow through `_route_group_failed`. `scripts/rag/ingestion/file_routing.py`: `_KNOWN_NON_ENUM_REASONS = frozenset({"embedding_partial_failure"})` allowlists only the literal, so an exception-text reason fails `_is_known_reason` and logs `Unknown ingest failure reason %s for %s`. `IngestionFailureReason.UNEXPECTED_FAILURE` is used only by `_process_url_groups`, never on the per-chunk path. `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` documents failures as carrying `IngestionFailureReason` values.

## Problem

Failure counts and filters keyed on `failure_reason` cannot work when the value is exception prose (which can carry paths or URLs); the "unknown reason" warning fires on pipeline-produced values, converting a real signal into noise.

## Reason for Change

The repository's error taxonomy (`rag/exceptions.py`, `rag/enums.py`) and the documented ingestion vocabulary both require typed reasons; message text belongs in a separate field.

## Implementation Intent

Map each caught exception class to an `IngestionFailureReason` member (`EMBEDDING_FAILED` for HTTP-side failures, `STORAGE_FAILED` for filesystem failures, `UNEXPECTED_FAILURE` otherwise), carry the message text in a separate sidecar field (e.g. `detail`), and either replace the `"embedding_partial_failure"` literal with a registered enum member or record it as an approved non-enum reason with its justification.

## Target Files or Areas

- `scripts/rag/ingestion/embedding.py` (`ChunkFactory.prepare`)
- `scripts/rag/ingestion/ingester.py` (`ingest_url_group`, `_route_group_failed`, `_build_summary`)
- `scripts/rag/ingestion/file_routing.py` (`route`, `build_error_metadata`, `_journal_entry`, reason allowlist)
- `scripts/rag/enums.py` (vocabulary, if a member is added)
- `tests/rag/ingestion/` (sidecar reason assertions)

## Required Changes

- Every `failure_reason` written by the pipeline is an `IngestionFailureReason` value (or a recorded exception to the rule).
- Exception text moves to a dedicated sidecar/journal field.
- Tests pin the sidecar `failure_reason` values for the per-chunk exception path.

## Constraints

- Quarantine routing behavior (ragrev015 landed: integrity failures to `failed/` with `storage_failed`) unchanged.
- Existing journal line format may gain a field but must stay parseable.
- `rag_02_04` documentation updated with the final vocabulary.

## Acceptance Criteria

- `rg "str(e)" scripts/rag/ingestion/` shows no exception text reaching a `failure_reason` position.
- A per-chunk-exception test asserts the enum reason plus a non-empty detail field.

## Testing Expectations

Targeted pytest on the ingester/file-routing test modules. No full-suite run.

## Documentation Impact

`rag_02_04` reason vocabulary section must list the final typed reasons and the detail field.

## Out of Scope

`_process_url_groups`'s catch tuple semantics; sidecar file naming; journal retention policy (documented operator-managed).

## Dependencies

- `issues/done/20261108-131234_ragrev015_poison-chunk-groups-retried.md` (landed) — the quarantine contract this preserves.

## Unresolved Questions

- Whether `embedding_partial_failure` becomes a new enum member or a recorded non-enum reason (`Needs confirmation`, owner decision recorded by this issue).

## AI Implementation Instruction

Classification happens where each exception is caught; do not string-match messages to classify.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-043851
- **Related target files**: `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`
