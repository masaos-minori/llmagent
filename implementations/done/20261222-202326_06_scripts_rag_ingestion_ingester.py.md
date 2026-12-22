# Implementation procedure: scripts/rag/ingestion/ingester.py

## Goal
- Replace the `embedding_partial_failure` literal with the registered enum member and carry the failed-entry `detail` through the ingester's failure drains to routing (REQ-002, REQ-003, AC-1, AC-3).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 2).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/ingester.py:478` (`failed_all = [(p, "embedding_partial_failure") for p in prepared_paths] + failed_paths`) and `:554` (`_route_group_failed(self, failed_paths: Sequence[tuple[Path, str]])`, rebuilding 2-tuples before `route`) verified unchanged at revision bca66ea45e6a.
- Depends on the sibling documents `implementations/20261222-202326_01_scripts_rag_enums.py.md` (the member), `..._02_...pipeline_utils.py.md` (`FailedEntry`), `..._04_...embedding.py.md` (prepare emits 3-part entries) and `..._05_...file_routing.py.md` (`route` consumes `list[FailedEntry]`).
- Cross-plan overlap judgment (`scripts/rag/ingestion/ingester.py` also targeted by the ingestrev004 and ingestrev005 Plans, processed later in this batch): compatible as recorded in those Plans' procedures — this document changes only the partial-failure tuple construction and the `_route_group_failed` funnel; the ingestrev004 (stale-check ordering) and ingestrev005 (seam annotations) procedures must not re-introduce free-text reasons or 2-tuple failed entries.
- Size-gate posture: `ingester.py` is 30660 B against the 32768 B gate (Plan Design predictable fallout check; re-verified) — the normalization adds a few lines, staying under the gate.

## Design decisions
- One funnel, not per-call-site tuples: `_route_group_failed` accepts both shapes and normalizes to `list[FailedEntry]` (3-part; missing detail becomes None), because its producers include `chunk_grouping.group`'s `list[tuple[Path, IngestionFailureReason]]` (2-part; chunk_grouping.py is not a Plan target row and stays untouched) plus this module's inline group-rejection lists at `:368`, `:379-387`, `:401-403` — leaving those 2-part constructions byte-unchanged minimizes the diff (Plan Design consumer scan: no consumer outside the target files reads the tuples).
- The partial-failure drain at `:478` constructs 3-part entries directly: `IngestionFailureReason.EMBEDDING_PARTIAL_FAILURE.value` with detail None (no per-file exception message exists in this path); `failed_paths` arriving from `ChunkFactory.prepare` are already 3-part (sibling row 4).
- `_is_known_reason` and `_KNOWN_NON_ENUM_REASONS` (file_routing) untouched — the enum member makes the value resolve through the enum branch (AC-3), and the allowlist stays per REQ-003.

## Alternatives considered
- Editing `chunk_grouping.py` to emit 3-part entries too: rejected — it is not a target row, its reasons are already typed, and the funnel normalization covers it (amending the frozen table for a non-defect row is unjustified).

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Partial-embedding branch (`:477-480`): `failed_all` becomes `[(p, IngestionFailureReason.EMBEDDING_PARTIAL_FAILURE.value, None) for p in prepared_paths] + failed_paths` with `failed_all: list[FailedEntry]` annotation; the `"embedding_partial_failure"` literal disappears.
- `_route_group_failed` (`:554-561`): parameter becomes `Sequence[tuple[Path, str] | FailedEntry]`; body normalizes each entry to `FailedEntry` (3-part kept as-is, 2-part gets detail None) and passes `list[FailedEntry]` to `self._file_router.route`.
- Import `FailedEntry` from `rag.ingestion.pipeline_utils` (module already imports from it).

### Method
- The group-validation and parse-failure constructions (`:368`, `:379-387`, `:401-403`, enum-member 2-part lists) stay byte-unchanged; the normalization is the single new code path.

### Details
- `RejectedFileEntry` (`:128-131`) summary bookkeeping and its `str(reason)` conversion (`:609`) stay — they read `RoutingResult`, not failed entries.
- Enum member value equals the old literal exactly (`embedding_partial_failure`), so historical sidecar/journal comparisons stay consistent (REQ-003).

### Companion test files
- None: the row's Related Tests file is itself a Plan row with its own document.

## Compatibility considerations
- `route` call sites in `ingester.py` all funnel through `_route_group_failed` or the partial-failure drain, so the strict `list[FailedEntry]` input at routing (sibling row 5) is satisfied; test-direct `route(...)` 2-tuple calls in `test_ingester.py` are adapted by the row 7 document.
- Routing counters (`_record_routing`, `_build_summary`, ingestion summary fields) unchanged (AC-4 posture; `test_ingestion_summary.py` pins green beyond the row 8 document's text-assertion updates).

## Security considerations
- N/A: vocabulary and shape propagation; no new data exposure (detail text already logged at the catch points).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_ingestion_summary.py -q` (Plan Phase 5 targeted set).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- No `embedding_partial_failure` string literal in `ingester.py` (REQ-003); a per-chunk exception's message reaches the sidecar `detail` through prepare → route (AC-2 chain, pinned by the row 7 document).

## Out of Scope
- `chunk_grouping.py` (untouched); the sidecar/journal field work (row 5); `_process_url_groups`' catch tuple semantics (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Use the enum member in the partial-embedding drain | Completed | 20261223-074900 | 20261223-074900 | failed_all now list[FailedEntry] built from IngestionFailureReason.EMBEDDING_PARTIAL_FAILURE.value with detail None; the free-text literal is gone |
| 2 | Normalize failed entries in _route_group_failed | Completed | 20261223-074900 | 20261223-074900 | _route_group_failed takes a union of 2-tuple and FailedEntry and normalizes with starred unpacking (3-part kept, 2-part gets detail None); enum-member 2-part constructions at the group-validation/parse drains stay byte-unchanged; FailedEntry imported from pipeline_utils |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-075028 | 20261223-075028 | ruff/mypy clean; targeted pytest 195 passed; gates Pass |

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
- **Requirement ID**: `REQ-002` (detail propagation through the failed-entry shape), `REQ-003` (enum member at the partial-failure drain)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `scripts/rag/ingestion/ingester.py`
