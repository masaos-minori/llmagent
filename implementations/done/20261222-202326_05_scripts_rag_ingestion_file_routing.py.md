# Implementation procedure: scripts/rag/ingestion/file_routing.py

## Goal
- Consume the 3-part failed entries at the route layer: the route catch stores a mapped reason plus `detail`, and `detail` appears as a key in the `.error.json` sidecar metadata and as an optional key in the journal entry (REQ-001, REQ-002, AC-1, AC-4).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 2).

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — `scripts/rag/ingestion/file_routing.py:197` (route move-failure catch writing `str(e)` into the `RoutingResult` reason position), `:79` (`_journal_entry`), `:331` (`build_error_metadata`), `:39` (`_KNOWN_NON_ENUM_REASONS`, stays per REQ-003), `:42` (`_is_known_reason`) verified unchanged at revision bca66ea45e6a; `:328` (`str(e)` in `_write_error_sidecar`'s return) is `sidecar_error` outcome text, outside the failure_reason position by AC-1's definition and stays.
- Depends on the sibling document `implementations/20261222-202326_02_scripts_rag_ingestion_pipeline_utils.py.md` (`FailedEntry`, `map_failure_class`); the module already imports `pipeline_utils` (`ENVELOPE_SCHEMA_VERSION`, `read_chunk_json` at `:26-30`).
- Cross-plan overlap judgment (`scripts/rag/ingestion/file_routing.py` also targeted by `plans/20261222-182925_ingestrev005_seam-annotation-drift.md`, processed later in this batch): compatible as recorded when 005's procedure is generated — this document's journal/sidecar change is additive (`detail` key only, AC-4); 005 edits must not remove keys this document adds. The ingestrev005 procedure records the compatibility check against this document.

## Design decisions
- `RoutingResult` gains `detail: str | None = None` as the last dataclass field (after `sidecar_error`), so every existing positional construction up to `sidecar_error` stays valid; the route catch uses the keyword (`detail=str(e)`).
- `detail` in the sidecar is always present (value `None` when the failed entry has no message): a key-set pin (`test_file_routing.py` key-set assertions) stays simple and the envelope stays uniform; `validate_envelope` checks the version string, not the key set, so no envelope version bump (Plan Design persisted-schema check).
- `detail` in the journal is optional (`_journal_entry` adds the key only when `result.detail is not None`) per REQ-002 — journal readers see the key only where message text exists, keeping old lines' shape for message-less entries.
- Route catch mapping: the move-failure catch is an `OSError`-typed catch, so `map_failure_class(e)` yields `STORAGE_FAILED` — the same reason quarantine already pins for integrity failures (AC-4 "storage_failed to failed/" posture preserved).

## Alternatives considered
- Keep the message inside `failure_reason` for the routing catch only: rejected — that is exactly the free-text position AC-1 audits (the exception is the routing layer's own `str(e)` at `:197`).
- Omit `detail` from the sidecar when absent: rejected against the companion row's key-set wording (`detail` in the sidecar key set) — uniform presence is cheaper for consumers.

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure
- `RoutingResult` (`:61-68`): add `detail: str | None = None` after `sidecar_error`; extend the class docstring line to name the detail field.
- `route` (`:138-140`): parameter `failed_paths: list[tuple[Path, str]]` becomes `list[FailedEntry]` (import `FailedEntry` and `map_failure_class` from `rag.ingestion.pipeline_utils`); the failed loop (`:212`) unpacks `for path, reason, detail in failed_paths:`.
- Failed loop body: `self.build_error_metadata(path, reason, detail)`; each `RoutingResult` built in the failed branch (moved/skipped-conflict outcomes around `:215-250`) carries `detail=detail`.
- Route move-failure catch (`:190-200`): reason slot becomes `map_failure_class(e).value` and add `detail=str(e)`; the log call and `DB_COMMITTED_ROUTING_PENDING` status stay.
- `build_error_metadata` (`:331`): signature `(self, path: Path, failure_reason: str, detail: str | None = None)`; include `"detail": detail` in both envelope branches (normal and unreadable-payload), and update the docstring's key list.
- `_journal_entry` (`:79-91`): after the existing key block, `if result.detail is not None: entry["detail"] = result.detail`.
- `_KNOWN_NON_ENUM_REASONS` and `_is_known_reason` stay unchanged (REQ-003 allowlist clause).

### Method
- Additive-field discipline: every old positional `RoutingResult(...)` construction stays byte-valid; only the failed-branch constructions gain `detail`.

### Details
- `test_file_routing.py:65` calls `build_error_metadata(path, "parse_failed")` through its `_metadata` helper — stays valid through the default parameter.
- `_journal_moved_sources` reads only the moved entries' `source` key; the optional `detail` key does not affect the moved cache.

### Companion test files
- `tests/rag/ingestion/test_file_routing.py`
  - Procedure: failed-entry constructions at `:111`, `:133`, `:149` become 3-part (`(path, "validation_failed", None)`-style); the sidecar key-set assertion at `:91` (unreadable-payload branch) gains `"detail"`; the normal-branch assertions (`:72` area, `metadata["failure_reason"] == "parse_failed"`) stay green with `detail` present; a new assertion (new) pins that a failed entry built with a message lands in the sidecar's `detail` value (AC-2 sidecar half).
  - Validation: `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` (Plan Phase 5 targeted set).

## Compatibility considerations
- Journal lines remain parseable JSON with an additive optional key (AC-4); no journal reader in `tools/` or `db/` parses `journal.jsonl` (Plan Design consumer scan).
- The `sidecar_error` write-failure contract (`_write_error_sidecar` return text, its tests) stays green untouched (Plan Design predictable fallout check).
- Quarantine behavior unchanged: integrity failures still move to `failed/` with a storage reason (AC-4); `DB_COMMITTED_ROUTING_PENDING` posture unchanged.

## Security considerations
- Typed reasons make sidecar/journal counting and filtering trustworthy; free-text exception messages are confined to `detail`, where they cannot forge a taxonomy value (AC-1).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` (Plan Phase 5 targeted set; companion updates are this document's work).
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence with `diff-cover --fail-under=90`.

## Completion criteria
- The route catch reports a mapped reason with the message in `detail` (AC-1 position audit); sidecar key set contains `detail`; journal entries with message text contain `detail`, others keep the old key set (AC-2 sidecar/journal half, AC-4).

## Out of Scope
- The mapper body (row 2); `sidecar_error` write-failure text (stays); journal retention policy (Issue Out of Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `detail` to RoutingResult and carry it through route/build_error_metadata/_journal_entry | Completed | 20261223-074900 | 20261223-074900 | RoutingResult gained detail (after sidecar_error); route takes list[FailedEntry]; failed loop unpacks (path, reason, detail), build_error_metadata(path, reason, detail), all failed-branch results carry detail=detail; both sidecar envelopes include the detail key; _journal_entry adds detail when not None |
| 2 | Map the route catch reason | Completed | 20261223-074900 | 20261223-074900 | Route move-failure catch now RoutingResult(..., map_failure_class(e).value, detail=str(e)); log call and DB_COMMITTED_ROUTING_PENDING status unchanged |
| 3 | Update the companion sidecar/journal pins | Completed | 20261223-074900 | 20261223-074900 | test_file_routing.py: three failed-entry constructions gained the None detail; unreadable-payload key set pins detail; new test_failed_entry_detail_lands_in_the_sidecar pins AC-2 sidecar half |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074900 | 20261223-074900 | ruff/mypy clean; targeted pytest 195 passed; gates Pass |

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
- **Requirement ID**: `REQ-001` (route catch maps through the shared mapper), `REQ-002` (detail in sidecar metadata and journal entry)
- **Source issue**: `issues/done/20261221-043851_ingestrev002_free-text-failure-reasons.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-202326
- **Related target files**: `scripts/rag/ingestion/file_routing.py`, `tests/rag/ingestion/test_file_routing.py`
