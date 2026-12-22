# Implementation procedure: scripts/rag/ingestion/document_manager.py

## Goal
- Compute the staleness verdict in `handle_existing_document` from the stored snapshot it already reads and carry it through `decide_existing_document` as a fourth contract element fed by a new `new_fetched_at` input, adding no freshness read (REQ-001, AC-1, AC-2).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 1)

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 at revision bca66ea45e6a — all 16 citations `unchanged`; anchors re-read directly: `scripts/rag/ingestion/document_manager.py:61` (`handle_existing_document` returning the 3-tuple `(doc_id, skip, replace)`), `:79` (`read_stored_freshness` call — the decision's single read), `:187` (`decide_existing_document`), `scripts/rag/ingestion/etag_manager.py:34` (single-SELECT owner), `:98` (`is_stale_incoming`), `:142` (`_is_stale_update` rule body).
- Single-read invariant: the verdict must reuse the `stored: StoredFreshness | None` already in hand (`:79`); calling `ETagManager.is_stale_incoming` here would add a second read and is forbidden by the Plan Constraint (Plan Design decision: verdict carried through the contract, not recomputed).
- Cross-plan overlap judgment (`check_plan_target_overlaps.py`): `document_manager.py` is targeted only by this Plan. The ingester side is the sibling document (row 2).
- The guard module `etag_manager.py` stays unmodified (Reference File; Plan Out-of-Scope "guard semantics unchanged") — this document mirrors the rule in a private helper instead of importing private `ETagManager` methods or editing the guard module.

## Design decisions
- Contract shape: 4-tuples, keeping tuple positions (not a dataclass) because every production and test consumer already unpacks tuples; the added element is the 4th. `handle_existing_document` returns `(doc_id, skip, replace, stale_candidate)`; `decide_existing_document` returns `(doc_id, skip, replace, stale_candidate)` with `stale_candidate` (new) False on every non-replace route (`(None, False, False, False)`, `(None, True, False, False)`, `(doc_id, False, False, False)`) and on the force and file paths (Plan REQ-001 "the verdict is False on the file path").
- New keyword-only input: `decide_existing_document(..., new_fetched_at: str | None = None)` and `handle_existing_document(..., new_fetched_at: str | None = None)` — keyword-only with a None default so existing positional call shapes stay valid; None means "no verdict information" and yields False (no pre-check can fire).
- Verdict computation lives in a private static helper `_stale_candidate(stored: StoredFreshness, new_fetched_at: str | None) -> bool` on `DocumentManager`, mirroring the guard contract exactly: empty `new_fetched_at` raises `ValueError("new_fetched_at must be a non-empty string")` only on the HTTP replace branch where the verdict is computed; incoming parse failure raises `InvalidIncomingTimestampError`; stored parse failure raises `InvalidStoredTimestampError`; strict `new_dt < stored_dt` compares timezone-normalized `fromisoformat` values; an empty stored `fetched_at` yields False (mirrors `_is_stale_update` returning None). `datetime` and the two exception types are imported in `document_manager.py` (`rag.exceptions` is already imported there for other exception types — verify and extend).
- Verdict computed only in the final HTTP replace branch (after the unchanged-validator skip and the file branch): the unchanged-skip and file paths never parse `new_fetched_at`, so file semantics and already-registered skips are behaviorally untouched (Plan Risks file-URL mitigation).
- The verdict's parse errors happen after the decision's single read (the read is needed for the validator comparison itself): the decide path can perform one read before a malformed-value raise — the extended single-read pin asserts at most one read per decision call, never two (AC-2 wording "at most once").

## Alternatives considered
- Calling `ETagManager.is_stale_incoming` at decision time: rejected — second read per decision, violates the Constraint (Plan Design recorded rejection).
- Returning a named dataclass instead of a 4-tuple: rejected — the frozen table names mock-shape and decide-shape updates, not a consumer migration; the tuple addition is the smaller contract change.

## Implementation
### Target file
`scripts/rag/ingestion/document_manager.py`

### Procedure
- `handle_existing_document` (`:61-110`): add keyword-only `new_fetched_at: str | None = None` after `last_modified`; extend the return annotation to `tuple[int, bool, bool, bool]`; return `(existing_doc_id, False, True, False)` on the force route, `(existing_doc_id, True, False, False)` on the stored-missing, file-unchanged, and unchanged-validator skips, `(existing_doc_id, False, True, False)` on the file-changed route, and on the final HTTP replace route `(existing_doc_id, False, True, self._stale_candidate(stored, new_fetched_at))`. Extend the docstring's Returns block with the fourth element's meaning (a pre-check hint: the incoming generation is older than the stored row).
- Add the private static `_stale_candidate` (new) helper per the Design decisions (mirror the `etag_manager.py:121-165` parse/compare bodies; keep error texts byte-identical to the guard's so tests can pin the same messages).
- `decide_existing_document` (`:187-227`): add keyword-only `new_fetched_at: str | None = None`; unpack the 4-tuple from `handle_existing_document`; return `(None, True, False, False)` on skip, `(existing_doc_id, False, True, stale_candidate)` on replace, `(existing_doc_id, False, False, False)` on reused-as-is, `(None, False, False, False)` on not-registered; update the docstring tuple description.
- Extend the import line at `:22` only if `datetime` members or the exception types are not yet imported (check current module imports at implementation time).

### Method
- Pure contract extension: existing decision branches keep their order and values; the only new computation is the private helper call on the HTTP replace branch.

### Details
- `_has_validator` and `_is_file_unchanged` stay untouched; the verdict branch is reached only when the unchanged-validator equality check failed (a genuine replace candidate).
- The stored-missing route (`stored is None`) returns verdict False: `_stale_candidate` (new) is never called with a None stored value.

### Companion test files
- `tests/rag/ingestion/test_ingestion_freshness.py`
  - Procedure: update every decide/handle shape assertion to the 4-tuple: `test_decide_not_registered_shape` (`:255`, expects `(None, False, False, False)`), `test_decide_reused_as_is_shape` (`:273`, stub return and expected result gain the fourth False), the live-`DocumentManager` decide pins at `:178` (`test_unchanged_file_skips_reingest` → `(None, True, False, False)`), `:252` (`test_non_file_url_uses_etag_update_path` mock stub → 4-tuple), and `:936` (`test_http_missing_stored_row` → `(999, False, False, False)`); mock stubs at `:227`, `:276` (and any other `handle_existing_document.return_value` in the file) gain the fourth element.
  - Add the row 3 pre-check tests at the decision level (the module's harness is decision-level: `TestFreshnessAtomicity` at `:431` drives real `DocumentManager` calls against the fake DB; no embedding pipeline harness exists here — the ingestion-side zero-embedding pin lives in row 2's companion, see Compatibility considerations): new tests in `TestDecideExistingDocumentFreshness` pin (a) a stale HTTP replace decision (`new_fetched_at` older than the stored `fetched_at`, seeded via `_seed_document` / `_make_fake_db`) returns verdict True, (b) a fresh replace decision returns False, (c) an empty stored `fetched_at` returns False.
  - Add the extended decide-path single-read pins (new tests in `TestFreshnessReadCounts` at `:975`, reusing the `_counting_etag_mgr` fixture at `:952` adapted to a `DocumentManager`/`DocumentStore` decide call): a stale HTTP replace decision reads the stored row at most once (verdict computed from the same snapshot — assert `freshness_reads <= 1`); a malformed or empty `new_fetched_at` on an HTTP replace decision raises `InvalidIncomingTimestampError`/`ValueError` before any second read (assert raises, `freshness_reads <= 1`, mirroring `test_malformed_incoming_performs_zero_reads` at `:1009` at the decide level — one read is legitimate for the decision itself).
  - Keep `test_file_payload_older_mtime_replaces_with_incoming_metadata` at `:691` green unmodified (Plan Risks file-path mitigation: the carried verdict never fires on file URLs).
  - Validation: `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py` (Plan Validation plan).

## Compatibility considerations
- AC-1's ingestion-side zero-embedding-call and `registered/` landing pins are the row 2 document's companion work in `tests/rag/ingestion/test_ingestion_summary.py` (this module's harness is decision-level only); the row 3 decision-level pins above carry the same requirement through the contract.
- `tests/rag/ingestion/test_rag_ingester.py` mock shapes are covered by the sibling document (row 2's companion) — the two test files land in the same pass so no intermediate red state survives a gate run.
- `tests/rag/ingestion/test_rag_ingestion_pipeline.py` mentions `handle_existing_document` only in a comment (verified) — no shape pins break.
- The guard path (`transaction_commit.py` calling `is_stale_incoming`) is byte-unchanged; `test_ingester_etag_guard.py` stays green unmodified (AC-4).

## Security considerations
- N/A: no new data exposure; the verdict is a boolean computed from already-read row data.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py` (companion updates are this document's work; AC-1, AC-2).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90` on changed `scripts/` lines (Plan Phase 5).

## Completion criteria
- AC-2: `test_resolve_incoming_stale_issues_single_read` passes unmodified and the new decide-path pins show at most one read per decision call; AC-1 input: the 4-tuple contract exists for all decide routes.

## Out of Scope
- The ingester pre-check and counters (row 2 document); `etag_manager.py` (unchanged); docs wording (row 6 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the decide contract with the carried verdict | Completed | 20261223-082341 | 20261223-082341 | 4-tuple contract, keyword-only new_fetched_at, _stale_candidate helper landed as specified. |
| 2 | Update the companion decide-shape and read-count pins | Completed | 20261223-082341 | 20261223-082341 | All shape pins, verdict pins (a/b/c), and read-count pins landed. Adaptation: added TestStaleCandidate calling the helper directly to pin its guard-byte-identical error texts; the decide path raises via the guard before the helper, so the helper's own raise branches were otherwise uncovered. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-082341 | 20261223-082341 | pytest 52 passed; ruff/mypy clean; lint-imports 10 kept; gates Pass; diff-cover document_manager.py 100%. |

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
- **Requirement ID**: `REQ-001` (verdict carried through the decide contract)
- **Source issue**: `issues/done/20261221-043853_ingestrev004_embed-cost-before-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-182335_ingestrev004_embed-cost-before-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-205448
- **Related target files**: `scripts/rag/ingestion/document_manager.py`, `tests/rag/ingestion/test_ingestion_freshness.py`
