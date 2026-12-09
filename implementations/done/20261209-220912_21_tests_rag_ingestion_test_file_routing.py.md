## Goal

Create the test module that pins the `.error.json` sidecar contract: both `write_error_metadata()` branches
write the canonical envelope keys sourced from the constants, and `chunk_index` stays an integer (REQ-006
single canonical envelope key set).

## Scope
**Release unit**: N/A: not part of a release unit

- New file `tests/rag/ingestion/test_file_routing.py` (does not exist at HEAD `70d4833ce`).
- Pins for `scripts/rag/ingestion/file_routing.py:263-306` `write_error_metadata()`:
  - parsed branch: `schema_version == ENVELOPE_SCHEMA_VERSION`, `artifact_type == ARTIFACT_TYPE_CHUNK`,
    `created_by == "rag_ingester"`, `failure_reason` echoed, `timestamp` parseable, `chunk_index` an `int`,
    `url` and `source_file` present only when non-empty.
  - unreadable-payload branch: the envelope keys plus `error` are present, and no payload-derived key appears.
- One routing-level pin: `FileRouter.route()` writes the sidecar next to the moved file under
  `failed/<stem>.error.json`, and the written JSON carries `artifact_type`.

## Assumptions
- Row 18 (`scripts/rag/ingestion/file_routing.py`) lands first; the `artifact_type` pins are written against
  the version that emits it.
- The frozen row's evidence claim is confirmed: no test module calls `write_error_metadata()` directly except
  `tests/rag/ingestion/test_ingester.py:1663-1674`, which pins `chunk_index` through an `RagIngester` fixture
  and does not cover the envelope keys or the unreadable branch. `tests/rag/ingestion/test_ingester.py:1676-1687`
  pins the sidecar name and `chunk_index == 0` through `route()`.
- `FileRouter.__init__(registered_dir, chunk_dir)` (`:102-105`) takes only two paths, and `route()` creates
  `registered/` and `failed/` itself (`:121-123`), so a `tmp_path`-only fixture is sufficient; no database,
  embedding, or network fixture is needed.
- Failure reasons must come from `scripts/rag/exceptions.py:51-59` (`IngestionFailureReason`) or
  `_KNOWN_NON_ENUM_REASONS` (`scripts/rag/ingestion/file_routing.py:30`); the tests use
  `"parse_failed"` and `"validation_failed"` so no unknown-reason warning is emitted.
- Frozen row 21 cites "`grep` finds no test consumer of `write_error_metadata`" and states the file is created
  by this Plan — confirmed at HEAD.

## Design decisions
- Build the chunk payload as a module-level literal copied from
  `tests/rag/ingestion/test_pipeline_utils_strict.py:47-66` (`CHUNK_PAYLOAD`) and write it with
  `orjson.dumps`, instead of importing `test_ingester.py`'s `_write_chunk`/`_ChunkSpec` helpers: cross-test-module
  imports are not a pattern in this repository's ingestion tests, and each module owns its own fixtures.
- Assert on the returned dict for `write_error_metadata()` and on the re-read sidecar file for `route()`: the
  two paths are the two ways a consumer meets the sidecar, and only the second proves the writer on disk.
- Expect `created_by == "rag_ingester"` as a literal rather than a constant: no canonical constant exists for
  the sidecar creator (`CREATED_BY_BY_TYPE` in `scripts/rag/ingestion/pipeline_utils.py:30-33` maps artifact
  types to artifact creators, and row 18 deliberately keeps the sidecar creator separate), so this pin records
  the current value as written.
- Use `datetime.datetime.fromisoformat(metadata["timestamp"])` rather than a regex: the writer uses
  `datetime.datetime.now(datetime.UTC).isoformat()`, and ISO parsing pins the format a consumer depends on.

## Alternatives considered
- Extend `tests/rag/ingestion/test_ingester.py` instead of creating a new file — rejected: row 21 exists to
  cover `write_error_metadata()` directly, and `test_ingester.py` builds a full `RagIngester` fixture, which
  is heavier than this contract needs and already exceeds 1700 lines.
- Assert the exact full key set in both branches — rejected for the parsed branch: `url`, `chunk_index`, and
  `source_file` are conditional by design (`:293-303`), so the pins assert presence and absence per fixture
  instead of one frozen key list.
- Assert `schema_version` against the literal `"1"` — rejected: row 18 replaces that literal with
  `ENVELOPE_SCHEMA_VERSION`, and a literal pin would let the two drift together.

## Implementation
### Target file
`tests/rag/ingestion/test_file_routing.py` (new)
### Procedure
- Write the module docstring naming the file under test, then import `FileRouter` from
  `rag.ingestion.file_routing`, the envelope constants from `rag.ingestion.pipeline_utils`, and `orjson`.
- Add a `_write_chunk_payload(tmp_path, **overrides) -> Path` helper that dumps the copied chunk payload and
  returns the written path.
- Add `TestWriteErrorMetadata` (new) with: `test_parsed_branch_carries_the_canonical_envelope` (new),
  `test_chunk_index_is_an_int` (new), `test_optional_keys_absent_when_empty` (new),
  `test_unreadable_payload_branch_keys` (new), and `test_unreadable_payload_branch_has_no_payload_keys` (new).
  Each builds `FileRouter(tmp_path / "registered", tmp_path / "chunk")` and calls
  `write_error_metadata(path, "parse_failed")`.
- Add `TestRouteSidecar.test_sidecar_written_next_to_failed_file`: write a chunk payload whose `chunk_type`
  is invalid so the reader rejects it, call `router.route([], [(path, "validation_failed")])`, then read
  `tmp_path / "failed" / f"{path.stem}.error.json"` and assert `artifact_type == ARTIFACT_TYPE_CHUNK`.
### Method
New test module: one payload helper, two classes, six pins; no conftest or shared fixture changes.
### Details
- `write_error_metadata()` logs a warning for an unreadable payload; the pins do not assert on logging, so no
  `caplog` fixture is needed.
- The unreadable-payload branch is reached by writing a payload that fails `read_chunk_json`, for example a
  truncated JSON body or a payload with an invalid `chunk_type`; use a payload missing a required domain key
  so the failure is unambiguous.
- `route()` records a journal under the chunk directory; the pins do not read the journal, so each test uses a
  fresh `tmp_path` and journal state cannot leak between pins.

## Compatibility considerations
- New test file only; it pins the behavior row 18 adds and the conditional-key behavior that already exists.
- The two pins that mirror `test_ingester.py:1663-1674` and `:1676-1687` overlap deliberately: the existing
  pins assert `chunk_index`, this module asserts the envelope, and neither replaces the other.

## Security considerations
N/A: test-only file. The sidecar contents are derived from a local chunk payload and a fixed reason string.

## Rollback considerations
N/A: delete the file (it is created by this Plan) or revert the commit together with row 18's change.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/rag/ingestion/test_file_routing.py` | all six pins pass |
| Existing sidecar pins | `uv run pytest tests/rag/ingestion/test_ingester.py -k "error_sidecar or generation_scoped_name"` | unchanged, green |
| Mutation check | delete the `artifact_type` entry from the parsed-branch payload in `scripts/rag/ingestion/file_routing.py` locally, run this module, then revert | the envelope pins fail (AC-006) |
| Discovery | `uv run pytest tests/rag/ingestion/ --collect-only -q` | the new module is collected |
| Lint | `uv run ruff format --check tests/rag/ingestion/test_file_routing.py`; `uv run ruff check tests/rag/ingestion/test_file_routing.py` | clean |

## Completion criteria
- Both `write_error_metadata()` branches write `schema_version`, `artifact_type`, `created_by`, and a test
  fails when the envelope key is removed (AC-006).
- A non-integer `chunk_index` reaching the sidecar fails a test (AC-006).
- The sidecar written by `route()` on disk carries `artifact_type`, not only the returned dict.

## Out of Scope
- `scripts/rag/ingestion/file_routing.py` (row 18).
- `scripts/rag/ingestion/pipeline_utils.py` (row 16) — read-only source of the constants.
- Routing journal semantics, which `tests/rag/ingestion/test_generation_lifecycle.py` and
  `tests/rag/ingestion/test_ingester.py` already cover.
- `docs/21_rag/rag_05_04-error-handling-reference.md` (row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the payload helper and the envelope pins | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 2 | Add the `route()` on-disk sidecar pin | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 3 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |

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
- **Requirement ID**: REQ-006 (one canonical envelope key set, including the error sidecar)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/rag/ingestion/test_file_routing.py`
