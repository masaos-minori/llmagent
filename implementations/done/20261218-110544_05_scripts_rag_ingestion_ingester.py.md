## Goal

Derive the `source_type` log field in `scripts/rag/ingestion/ingester.py` from the shared rule (REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 at HEAD `6bf1c3e2d`: the expression `src_type = "file" if url.startswith("file://") else "http"` sits at `:100` inside `IngestUrlResult.log_ingestion_result` (a staticmethod at `:90`), with the `extra={"doc_id": ..., "source_type": src_type, "stage_name": "ingester"}` payload at `:108`; `rag.utils` is not imported there yet; the file is 27431 B (gate 32768 B; grew from the 26691 B recorded at generation because the ingestrev001 batch `20261218-101924` landed after generation).
- Landing order: after seq 01 (the rule exists). Cross-batch: the ingestrev001 batch `20261218-101924` has landed (its `__init__`, `ingest_all` and `pipeline_utils` edits are in place), and the ingestrev003 batch `20261218-104852` seq 05 has landed (its `get_or_create` call is now at `:407`); this row edits only the `:100` expression — different statements, no interaction (recorded in both plans and in the plan's Assumptions).
- `log_ingestion_result` is called at `:469` inside `ingest_url_group`; a `file://` group only reaches it when grouping accepted the url, and grouping rejects the empty-path case before this point (seq 02), so the values stay exactly `file` and `http` (plan Step 2 correction: the documented `source_type` contract in `docs/21_rag/rag_05_03-logging.md:42` describes the chunk-stage discard log; the ingester's values are pinned only by test).

## Design decisions
- Replace only the condition operand with `is_local_file_url(url)` (new); the ternary, the two value strings, the log message and the `extra` payload are untouched.
- Companion test addition lives in `tests/rag/ingestion/test_ingester.py` (the plan's Tests section names this file, though it is not a target row): a new test class calling `IngestUrlResult.log_ingestion_result` and asserting the emitted `source_type` is `file` for a local URL and `http` otherwise. Capture: the module `logger` is a `shared.logger.Logger` whose wrapped logging logger sets `propagate=False` (scripts/shared/logger.py), so caplog cannot see the records; the test attaches a list handler directly with `ingester_module.logger.addHandler(...)` / `removeHandler(...)` — the pattern `tests/rag/ingestion/test_chunk_grouping.py` already uses — and reads the `source_type` attribute the `extra` payload puts on the LogRecord.

## Alternatives considered
- Deriving `source_type` from the doc row or routing state instead of the url: rejected — the plan keeps the field's current derivation and only names its rule.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Add `from rag.utils import is_local_file_url` to the `rag` import block (after `rag.models_data`, ruff isort order).
- Replace `url.startswith("file://")` at `:100` with `is_local_file_url(url)` (new).
- In `tests/rag/ingestion/test_ingester.py`, add `test_log_ingestion_result_source_type_file` (new) and `test_log_ingestion_result_source_type_http` (new) asserting the `source_type` extra field for a `file:///data/doc.md` url and an `https://example.com/doc` url (handler-capture pattern per Design decisions; import `IngestUrlResult` and the `rag.ingestion.ingester` module for the logger attribute).

### Method
- Plan Phase 2; run the pipeline suites after the change (`uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q`).

### Details
- After the change `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/ingester.py` reports nothing (AC-3).

## Compatibility considerations
- Mock-based pipeline tests accept the change trivially (no signature change); the new tests are the only test-file edits in this row.

## Security considerations
N/A: predicate substitution in a log field.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | unit over `log_ingestion_result` + pipeline suites | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q` | Green (AC-3) |
| Readback | rg | `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/ingester.py` | No hit (AC-3) |
| Types | Static | `uv run mypy scripts`; `uv run ruff check` | Green |

## Completion criteria
- `source_type` is `file` for a local URL and `http` otherwise, derived through `is_local_file_url` (new), pinned by the two new tests (AC-3).

## Out of Scope
- The rule (seq 01); the grouping empty-path test (seq 07); the chunk-read cache and `get_or_create` call-site rows (ingestrev001/ingestrev003 batches); docs (seq 08-10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | Add the two `source_type` tests in `tests/rag/ingestion/test_ingester.py` (companion file) | Completed | — | — | tests landed 20261218 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |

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
- **Requirement ID**: `REQ-003` (uses the rule for `source_type`); `REQ-004` (no literal remains); `REQ-005` (source_type tests)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `scripts/rag/ingestion/ingester.py`
