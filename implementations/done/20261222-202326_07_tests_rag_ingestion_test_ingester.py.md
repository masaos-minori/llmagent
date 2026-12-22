# Implementation procedure: tests/rag/ingestion/test_ingester.py

## Goal
- Update the pinned prepare test to the typed-reason-plus-detail failed-entry shape and add the per-chunk exception regression test asserting enum reason plus non-empty `detail` (REQ-002, REQ-004, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — pins verified unchanged at revision bca66ea45e6a: `tests/rag/ingestion/test_ingester.py:387` (`test_prepare_records_failure_reason_strings` — asserts `{path.name: reason for path, reason in failed}`), `:1072`/`:1073` (by_stem `failure_reason` value assertions), `:1181`/`:1834` (direct `route([], [(path, reason)])` 2-tuple calls), `:1196` (unknown-reason warning pin, must stay behavior-green per AC-3).
- Depends on the sibling code documents landing first (rows 1-6); this file's updates run in the same implementation pass.
- New test names are written in plain words here; the implementing pass names them following the file's existing `test_*` style.

## Design decisions
- `test_prepare_records_failure_reason_strings` keeps its three-case matrix and reason values; only the unpacking and a detail assertion change: `{path.name: reason for path, reason, _ in failed}` unchanged semantics, plus `all(detail is None for _, _, detail in failed)` — this path's failures come from returned enum values, not exceptions, so detail must be None here; the exception-path detail is pinned by the new test instead.
- New per-chunk exception test (new, two half-assertions in one test): a chunk whose embed call raises `httpx.RequestError` — assert at the `prepare` level the failed entry is `(path, "embedding_failed", <message text>)` (mapper branch + detail), and at the routing level (feeding the entry through the ingester's drain) the `.error.json` sidecar carries `failure_reason == "embedding_failed"` and a non-empty `detail` equal to the message (AC-2 full chain).
- Direct `route` 2-tuple calls at `:1181` and `:1834` gain the third element (`None` detail): mechanical adaptation of the call shape only; the AC-3 warning assertions (`"Unknown ingest failure reason"` logging, `failure_reason` carried through) stay byte-identical.

## Alternatives considered
- Pinning AC-2 only at prepare level: rejected — REQ-002's observable contract is the sidecar `detail`; the routing half is where the field must appear (AC-2 names the field).

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- In `test_prepare_records_failure_reason_strings` (`:387-425`): adapt the comprehension unpacking to 3-part tuples and add the detail-None assertion for the returned-failure matrix (reason values `embedding_failed`/`parse_failed`/`validation_failed` unchanged).
- Add the per-chunk exception test (new): reuse the class's `_write_chunk`/`_make_ingester`/patched-`_client.post` harness; the patched post raises `httpx.RequestError("embed transport boom", request=...)`; assert the prepare failed tuple and the sidecar `failure_reason`/`detail` as designed above.
- Adapt the 2-tuple `route` calls at `:1181` and `:1834` to 3-part entries with detail None.
- Do not change the AC-3 warning-path assertions at `:1180-1200` or the by_stem pins at `:1072-1073` beyond the tuple-shape adaptation elsewhere in their fixtures if the fixtures build failed entries.

### Method
- Shape adaptations are mechanical; the only new behavior pin is the new exception test. Existing enum-value expectations stay the same strings (typed reasons unchanged).

### Details
- If a helper in the file constructs failed entries for fixture routes, extend it with the None detail default so call sites stay short (the file owns its helpers).

## Compatibility considerations
- `tests/rag/ingestion/test_ingestion_summary.py` and `tests/rag/ingestion/test_file_routing.py` (sibling row 8 and row 5's companion) run in the same validation command and are updated there.
- Cross-plan overlap judgment: `test_ingester.py` is also targeted by the ingestrev003 Plan (processed later in this batch); compatibility is verified in ingestrev003's procedure against this document's edits — this document does not rename existing tests, only adds cases and adapts tuple shapes.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_file_routing.py -q` (Plan Phase 5 targeted set; new case passes, AC-3 pins green).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- AC-2: the new exception test asserts enum reason `embedding_failed` plus non-empty sidecar `detail`; `test_prepare_records_failure_reason_strings` and the unknown-reason warning test pass with unchanged reason values.

## Out of Scope
- Journal/sidecar key-set pins (rows 8 and 9's documents); the mapper's own unit coverage (covered through call sites).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the pinned prepare test and 2-tuple route calls | Completed | 20261223-074900 | 20261223-074900 | prepare test unpacks 3-part tuples and pins all-detail-None for the returned-enum matrix; the two 2-tuple route calls gained None; _route_capture annotations updated to list[FailedEntry] |
| 2 | Add the per-chunk exception regression test | Completed | 20261223-074900 | 20261223-074900 | New test_embed_exception_maps_reason_and_carries_detail: failed entry (path, embedding_failed, embed transport boom) and routed sidecar failure_reason/detail. Adaptation: patched embed_and_store raises instead of _client.post, because get_embedding catches httpx errors internally and no post-raised httpx exception can reach the prepare catch; embed_failed stays 0 for the catch path as pinned |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074900 | 20261223-074900 | AC-3 warning pins byte-identical; ruff/mypy clean; targeted pytest 195 passed; gates Pass |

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
- **Requirement ID**: `REQ-002` (detail pinned through prepare and sidecar), `REQ-004` (test updates)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
