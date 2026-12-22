# Implementation procedure: scripts/rag/ingestion/ingester.py

## Goal
- Pre-check the carried staleness verdict before `ChunkFactory.prepare` (zero embedding calls for stale replace candidates, files routed to `registered/`), report the race-window abort path's counts through `log_ingestion_result`, and add the additive summary counters distinguishing stale skips (row 2, REQ-001, REQ-003, AC-1, AC-3).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 2)

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 at revision bca66ea45e6a — all 16 citations `unchanged`; anchors re-read directly: `scripts/rag/ingestion/ingester.py:423` (the `decide_existing_document` 3-tuple unpack), `:424-427` (already-registered skip routes `chunk_files` then `IngestUrlResult.skip`), `:437` (`ChunkFactory.prepare` call), `:468-474` (`aborted_stale` branch returning skip with no log call), `:483` (`log_ingestion_result` on the normal path), `:568-615` (`_build_summary` counters, `chunks_skipped` at `:600`).
- Depends on the ingestrev002 Plan landing first in this batch (enum member at the partial-failure drain, `FailedEntry` (new) shapes, `route` signature): this document's edits are written against the post-002 file shape (`route` takes `list[FailedEntry]`; failed-list constructions are 3-part). Cross-plan overlap judgment (`scripts/rag/ingestion/ingester.py` shared with ingestrev002 and ingestrev005; `tests/rag/ingestion/test_ingestion_summary.py` shared with ingestrev002): compatible — this Plan adds a pre-check branch and counters, touches neither the reason vocabulary nor the journal/sidecar fields; the ingestrev005 procedure records its compatibility against both.
- Size gate: `ingester.py` is 30660 B at the batch revision; ingestrev002 adds a few lines and this Plan roughly 15 (Plan Design estimate) — combined stays under the 32768 B gate; `check_module_size.py` confirms at the gate run (Plan Risks mitigation).
- Owner decision per the Plan's recommended option: land separately from the embedw001 tuning plan (frozen scope); UNK-01 non-blocking.

## Design decisions
- `IngestUrlResult` gains two additive defaulted fields: `stale: bool = False` and `embedded_chunks: int = 0` (chunks whose embedding was paid for this group and then discarded on a stale skip). Defaults keep every existing construction byte-valid. `IngestUrlResult.skip` gains the keyword `skip(url: str, stale: bool = False)`; existing call shapes stay valid.
- Pre-check placement: immediately after the already-registered `skip` branch and before `effective_doc_id`/`ChunkFactory` setup: `if replace and stale_candidate:` — log a warning naming the pre-check skip (`"stale generation skipped before embedding: %s"`, extra url/stage_name), route `self._file_router.route(chunk_files, [])` through `self._record_routing` (exactly the already-registered skip's artifact disposition, Plan Assumption and the disposition documented by the ingestrev003 Plan), and return `IngestUrlResult.skip(url, stale=True)` (embedded_chunks stays 0). The in-transaction guard stays behind it as the race-safe authority (REQ-002).
- Abort path (race window, `aborted_stale` branch): before returning, (1) the existing warning gains `"embedded_discarded": len(prepared_chunks)` in its `extra` (embedding cost reaches the log as a structured field); (2) call `IngestUrlResult.log_ingestion_result(commit_result.doc_id, url, 0, len(chunk_files), 0, embed_failed)` — the group's counts now reach the standard result log line exactly as the normal path's do (REQ-003's literal call requirement; no exact-count test pins exist on the `=== done` line or this format per Plan Design grep); (3) return `IngestUrlResult.skip(url, stale=True)` with `embedded_chunks=len(prepared_chunks)`.
- `_build_summary` gains three additive counter fields after `chunks_skipped`: `chunks_skipped_stale_prechecked` (new) = count of skipped results with `stale` and `embedded_chunks == 0`; `chunks_skipped_stale_embedded` (new) = count of skipped results with `stale` and `embedded_chunks > 0`; `chunks_embed_discarded` (new) = sum of `embedded_chunks` (new) over those results (the embedw001 cost-accounting number). `chunks_skipped` keeps counting all skips (already-registered + both stale kinds) so `tests/rag/ingestion/test_ingestion_summary.py:212` and every existing pin stay green (Plan Assumption: additive only).
- `decide_existing_document` call site (`:423`): unpack the 4-tuple and pass `new_fetched_at=first_data.fetched_at` (the same value already forwarded to `commit_url_group` as `fetched_at` — no new read, Plan Constraint).

## Alternatives considered
- Pre-check by calling `is_stale_incoming` in the ingester: rejected (Plan Design) — second freshness read per decision, violates the single-read Constraint.
- Encoding the cost only in the log line: rejected — REQ-003 names the summary counters and AC-3 pins the summary distinction; the log carries the structured field as an aid, the counters are the testable contract.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- `IngestUrlResult` (`:60-77`): add `stale: bool = False` and `embedded_chunks: int = 0` after `failure_reason`; extend `skip` (`:71-73`) with the `stale: bool = False` keyword passing it through.
- Decide call site (`:423-431`): unpack `(doc_id, skip, replace, stale_candidate)`; add the `new_fetched_at=first_data.fetched_at` keyword; keep the existing skip branch byte-identical except it keeps returning the plain (non-stale) skip.
- Insert the pre-check branch after the skip branch per Design decisions (warning log, route via `_record_routing`, return the stale skip).
- `aborted_stale` branch (`:468-474`): extend the warning `extra` with the embedded-discard count; add the `log_ingestion_result` call; return the stale skip carrying `embedded_chunks=len(prepared_chunks)` (construct `IngestUrlResult.skip(url, stale=True)` and set the field via `dataclasses.replace(...)` or extend `skip` with the `embedded_chunks` (new) keyword — prefer the keyword so the frozen dataclass stays immutable).
- `IngestionRunSummary` (`:135-152`) and `_build_summary` (`:585-615`): add the three fields per Design decisions in the same order, computed exactly as specified; extend the class docstring and the `=== done` log stays unchanged (the new counters are not added to that line — the log line format is unpinned but stable for existing consumers).
- Update the `ingest_all`/`_build_summary` docstrings that enumerate counters.

### Method
- Additive-field discipline throughout: every existing construction and pin of the dataclasses stays valid through defaults; the only new control flow is the pre-check branch.

### Details
- The pre-check fires only when `replace` is True and the carried verdict is True — already-registered skips (verdict False) and file/force routes (verdict False per the row 1 contract) keep their current paths.
- Files routed by the pre-check are the unprepared `chunk_files` (no embedding was paid): the journal shows `moved` entries exactly like the already-registered skip path documented in `docs/21_rag/rag_02_04` (ingestrev003 row).

### Companion test files
- `tests/rag/ingestion/test_ingestion_summary.py`
  - Procedure: keep `:212` (`chunks_skipped == 1`) green; add pins (new tests in the file's run-summary harness): already-registered skip (decide stub `(None, True, False, False)`) → both stale counters 0 and `chunks_embed_discarded == 0`; pre-check skip (decide stub `(doc_id, False, True, True)` and no embed stub calls — assert the embedding client was not called and `chunks_skipped_stale_prechecked == 1`, `chunks_embed_discarded == 0`); race-window abort (`TransactionManager.commit` stub returning `CommitResult(doc_id, True)`) → `chunks_skipped_stale_embedded == 1`, `chunks_embed_discarded == <prepared count>`, and a caplog pin that the abort path emitted the `log_ingestion_result` line (match the message prefix `inserted 0/`) and the ingester warning record carrying the embedded-discard extra (pin through the record attributes; fall back to the formatted message if the shared logger does not expose extras).
  - Validation: `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_rag_ingester.py` (Plan Validation plan).
- `tests/rag/ingestion/test_rag_ingester.py`
  - Procedure: the seven `handle_existing_document.return_value` mocks at `:150`, `:173`, `:207`, `:273`, `:314`, `:355`, `:397` gain the fourth element `False` (mechanical shape update only; assertions unchanged). The ingester passes `new_fetched_at` from chunk payloads — mock deciders ignore the keyword, so mock call assertions stay green.
  - Validation: same command as above.

## Compatibility considerations
- Land after the ingestrev002 sibling documents (post-002 file shape assumed above) and before the ingestrev005 procedure's edits to this module are applied — 005 targets seam annotations and must keep the new branches intact.
- `check_module_size.py` at the gate confirms the combined ingestrev002 + 004 line additions stay under the 32768 B gate; if the combined delta approaches the limit, the gate failure is a signal to revisit, not to silently exceed.
- `diff-cover --fail-under=90` applies: the companion tests above cover the new branches (pre-check skip, abort path, counters).

## Security considerations
- N/A: counters and ordering optimization; no new data exposure (the structured log field carries a count, not payload text).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_ingester_etag_guard.py` (Plan Tests; guard module green unmodified).
- `uv run python tools/run_validation_gates.py`, `uv run lint-imports` (Plan Phase 5), then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- AC-1: the pre-check test shows zero embedding calls and `registered/` landing; AC-3: abort-path counts appear in the log line and summary, and the summary distinguishes stale from already-registered skips with existing pins green.

## Out of Scope
- The decide contract itself (row 1 document); the docs sentence (row 6 document); embedding retry/worker tuning (embedw001, Plan Out-of-Scope); the guard (`transaction_commit.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add stale/embedded fields and the pre-check branch | Completed | 20261223-082341 | 20261223-082341 | stale/embedded_chunks fields, skip keyword extension, and pre-check branch landed after row 1 and the ingestrev002 documents as ordered. |
| 2 | Report abort-path counts and extend the summary | Completed | 20261223-082341 | 20261223-082341 | Abort-path warning extra, log_ingestion_result call, and the three summary counters landed. |
| 3 | Update the companion summary and mock-shape pins | Completed | 20261223-082341 | 20261223-082341 | TestStaleSkipCounters (3 pins incl. inserted-0/ log line and embedded_discarded extra via a capturing handler) and the seven mock shape updates landed; chunks_skipped pin stayed green. |
| 4 | Run the validation sequence (`rules/toolchain.md`) incl. lint-imports and diff-cover | Completed | 20261223-082341 | 20261223-082341 | pytest 164+101 passed; ruff/mypy clean; lint-imports kept; diff-cover 95% overall. Adaptation: Plan's ~15-line estimate undercounted black's exploded-call expansion and ingester.py breached 32768 B; resolved by compressing only batch-added docstrings/comments (no behavior change) to 32582 B, keeping headroom for the ingestrev005 row; no split was needed. |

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
- **Requirement ID**: `REQ-001` (pre-check before embedding), `REQ-003` (abort-path counts and additive counters)
- **Source issue**: `issues/done/20261221-043853_ingestrev004_embed-cost-before-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-182335_ingestrev004_embed-cost-before-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-205448
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingester.py`
