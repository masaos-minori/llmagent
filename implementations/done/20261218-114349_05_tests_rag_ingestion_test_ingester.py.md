## Goal

Assert in `tests/rag/ingestion/test_ingester.py` that the ingestion result log carries the created document's real row id, and record a group that fails before commit keeping its previous id (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Adversarial verification 20261218 at HEAD `0ae160159`: the "no test for `log_ingestion_result`" claim is stale — `TestLogIngestionResultSourceType` at `:1833-1848` (added by the ingestrev004 batch) already captures one result-log record per direct call via a handler attached to `ingester_module.logger`; the new tests are end-to-end `ingest_url_group` log assertions, not duplicates, and follow the same handler pattern. The `TransactionManager(` constructions now sit at `:1591` and `:1707` (not `:1464`/`:1580`); both drive `_insert_chunks_batch` paths, and neither unpacks a commit result, so no unpacking adaptation is needed for this file. The `log_ingestion_result` production call is at `scripts/rag/ingestion/ingester.py:476-483` with the ternary at `:477`; the record carries `doc_id` via `extra`.
- Superseded evidence anchors: the file is unchanged since the evidence revision `632771286`
- Fixture convention: this file already runs the real `RagIngester` against in-memory SQLite with its local `documents`/`chunks` schema (`:39-57`) and its own chunk helpers (`_write_chunk`, `_DEFAULT_CHUNK`); new tests reuse them.
- Log-capture convention: the ingestion loggers do not propagate to the root handler, so the neighboring pattern of attaching `caplog.handler` to the module logger applies (`tests/rag/ingestion/test_rag_ingester_callback.py:100-115` does `document_manager.logger._logger.addHandler(caplog.handler)` then `caplog.at_level(..., logger="rag.ingestion.document_manager")`); the new tests attach to `rag.ingestion.ingester.logger._logger` with `logger="rag.ingestion.ingester"` and read the `doc_id` attribute that the `extra` dict merges into the record.
- Landing order: the shape-preserving tests pass on the current code (plan Phase 1); the created-row-id log test is written against the new contract and its failure against the current `-1` at `:451` is the recorded Phase 1 baseline (plan Phase 1: "the log test records that it fails against `-1`"); it goes green after seq 01/03 land. Cross-batch: the ingestrev004 batch `20261218-110544` (a `source_type` assertion) and the ingestrev005 batch `20261218-111732` (a whitespace-only chunk test) also target this file in different tests (plan Assumptions): compatible.

## Design decisions
- `test_created_document_log_carries_row_id` (new): run `ingest_url_group` over one chunk file for an unregistered URL, capture the `log_ingestion_result` record, read the created `documents.doc_id` from the database, and assert the record's `doc_id` equals it — the AC-4 test half. Before the production change it fails against `-1`; the failure is recorded, not suppressed.
- `test_failed_group_logs_previous_id` (new): a group that fails before commit (embedding failure via the existing embedding-mock helpers) logs the record with the decision method's `doc_id` for a registered document — the previous id, unchanged by this Plan (REQ-004's failure-path guarantee).
- Assertions are on the captured log record, not on the log file path: the tests never read `/opt/llm/logs/ingest.log`.

## Alternatives considered
- Patching `rag.ingestion.ingester.logger` with a `MagicMock` and inspecting `info` kwargs: viable but rejected in favor of the established `caplog.handler` attachment pattern the neighboring ingestion tests use.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- Add the two tests per Design decisions in the existing ingester-fixture style; re-anchor helper names against the current file at implementation time.
- Do not modify the IntegrityError tests (`:1436-1600` area): they exercise `_insert_chunks_batch` and the `STORAGE_FAILED` routing and stay untouched.

### Method
- Plan Phase 1 (add tests, record the created-row-id test failing against `-1` as the baseline) and Phase 2/3 (the tests go green with seq 01/03); run this file with the ingestion suite after each phase.

### Details
- The created-document test asserts against the row id read back from `documents` in the same in-memory connection the ingester used, so the assertion is a join test, not a value copy.

## Compatibility considerations
- Suite delta: 2 new tests recorded against the directory baseline (563 collected at 20261218) at AC-8.
- The unmodified assertions of `TestIntegrityErrorPropagation` keep validating `None`-on-`IntegrityError` after seq 03 changes the wrapper's return annotation.

## Security considerations
N/A: test-only change (in-memory SQLite, log capture).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | log-capture assertions on the real ingester | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Failed-group test green from Phase 1; created-row-id test red before and green after seq 01/03 (AC-4) |
| IntegrityError tests | unchanged assertions | `uv run pytest tests/rag/ingestion/test_ingester.py -q -k IntegrityError` | Green (AC-2 half) |
| Gates | Static | `uv run ruff check` | Green |

## Completion criteria
- The created document's log record carries the row id read from `documents`, a pre-commit failure keeps logging its previous id, and the created-row-id test's Phase 1 failure against `-1` is recorded (AC-4).

## Out of Scope
- The `chunks.doc_id` equality tests (owned by seq 04); the production log call change (seq 03); the IntegrityError tests' internals; `log_ingestion_result`'s body.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented 20261218: characterization tests green pre/post change; mutation witnesses 9 and 6 failures recorded; directory suite 591 passed |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | Implemented 20261218: characterization tests green pre/post change; mutation witnesses 9 and 6 failures recorded; directory suite 591 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented 20261218: characterization tests green pre/post change; mutation witnesses 9 and 6 failures recorded; directory suite 591 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 08 |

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
- **Requirement ID**: `REQ-004` (the result log carries the created row id); `REQ-005` (its test)
- **Source issue**: issues/20261214-215051_ingestrev007_dead-commit-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180501_ingestrev007_dead-commit-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-114349
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
