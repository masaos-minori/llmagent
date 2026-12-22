# Implementation procedure: scripts/rag/ingestion/embedding.py

## Goal
- Make `ChunkFactory.prepare`'s per-chunk catch branch classify through the shared mapper and carry the exception message as `detail` instead of writing it as the failure reason — the Issue's primary defect site (REQ-001, REQ-002, AC-1).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 2).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/embedding.py:210` verified unchanged at revision bca66ea45e6a (`failed_paths.append((path, str(e)))` inside the `httpx.HTTPStatusError, httpx.RequestError, OSError, ValueError, TypeError` catch), and the typed non-exception branch at `:201` (`failed_paths.append((path, result.value))`).
- Depends on the sibling documents `implementations/20261222-202326_02_scripts_rag_ingestion_pipeline_utils.py.md` (defines `map_failure_class` and the `FailedEntry` (new) alias) landing first.
- `pipeline_utils.py` is already imported by `embedding.py` (row evidence, verified).

## Design decisions
- Both producers emit the uniform 3-tuple: the typed non-exception branch at `:201` gets `detail=None` (`(path, result.value, None)` — there is no exception message for a returned failure), the exception branch appends `(path, map_failure_class(e).value, str(e))` (message kept verbatim as detail; `.value` keeps the reason slot a plain string).
- `failed_paths` local is annotated `list[FailedEntry]`; the `prepare` docstring's return description updates to name the shape ("(path, typed reason, optional detail)").

## Alternatives considered
- Log-only detail (drop the message from the data path): rejected — REQ-002 requires the message in the sidecar/journal `detail` field, and routing consumes it from the failed-entry shape.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
- Extend the module's `rag.ingestion.pipeline_utils` import with `FailedEntry` (new) and `map_failure_class` (the import line already exists).
- `failed_paths` declaration (`:184`): `list[tuple[Path, str]]` becomes `list[FailedEntry]`.
- Typed branch (`:201`): `failed_paths.append((path, result.value, None))`.
- Catch branch (`:210`): `failed_paths.append((path, map_failure_class(e).value, str(e)))`; the `self._log_ingest_failure(doc_id, path, e)` call and the catch tuple itself stay unchanged.
- `prepare` docstring (`:181`): name the 3-part failed-entry shape.

### Method
- No control-flow change: same futures loop, same exception categories, same logging; only the appended tuple changes (AC-1: exception text leaves the reason position and enters the detail position).

### Details
- `map_failure_class(e).value` covers all five catch categories: `httpx.HTTPStatusError`/`httpx.RequestError` -> `embedding_failed`, `OSError` -> `storage_failed`, `ValueError`/`TypeError` -> `unexpected_failure` (mapper fallback) — the previously raw `str(e)` values disappear from the reason position.

### Companion test files
- None: the row's Related Tests file is itself a Plan row with its own document, covering the pinned prepare test update.

## Compatibility considerations
- `prepare`'s return arity unchanged; the only production consumer is `ingester.py` (sibling row 6) which is updated in the same pass. The pinned test in `test_ingester.py` (`test_prepare_records_failure_reason_strings`, `:387`) is updated by the row 7 document to the new tuple shape with the same reason values.
- Cross-plan overlap judgment: `embedding.py` is not a shared target row in `check_plan_target_overlaps.py` findings; no ordering constraint with ingestrev003/004/005.

## Security considerations
- Exception messages (which can carry paths or server text) move from a taxonomy field they could corrupt to a dedicated text field that consumers treat as opaque (AC-4 journal parseability: `detail` is a plain string value).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py -q` (Plan Phase 5 targeted set; the updated prepare pin and new per-chunk test are the row 7 document's work).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- No `str(e)` in a reason position at `embedding.py` (AC-1 position audit); the prepare pinned test passes with typed reasons plus detail (row 7 document, AC-2 input).

## Out of Scope
- The mapper body (row 2); the routing/sidecar/journal consumption (row 5); `_process_url_groups`' catch tuple semantics (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Classify at the catch branch and emit the 3-part failed entry | Completed | 20261223-074900 | 20261223-074900 | prepare return type list[FailedEntry]; typed branch (path, result.value, None); catch branch (path, map_failure_class(e).value, str(e)); docstring names the 3-part shape |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074900 | 20261223-074900 | ruff/mypy clean; pinned prepare test updated in the test_ingester sibling; targeted pytest 195 passed; gates Pass |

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
- **Requirement ID**: `REQ-001` (catch calls the shared mapper), `REQ-002` (message becomes detail)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `scripts/rag/ingestion/embedding.py`
