## Goal

Give the `.error.json` sidecar the `artifact_type` envelope key and source the envelope values from the
canonical constants, so the failure artifact states which artifact type failed and cannot drift from the
reader-side key set (REQ-006 single canonical envelope key set).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/rag/ingestion/file_routing.py:279-285` (unreadable-payload branch): add
  `"artifact_type": ARTIFACT_TYPE_CHUNK` and replace the `"schema_version": "1"` literal with
  `ENVELOPE_SCHEMA_VERSION`.
- `:287-292` (parsed branch): same addition and constant substitution.
- Import `ARTIFACT_TYPE_CHUNK` and `ENVELOPE_SCHEMA_VERSION` alongside the existing `read_chunk_json` import
  at `:22`.
- Verified, not re-implemented: `chunk_index` is already written as an int (`:298-300`, via
  `read_chunk_json`'s `_validate_int_non_negative`), pinned at
  `tests/rag/ingestion/test_ingester.py:1663-1674`.

## Assumptions
- The frozen row cites `file_routing.py:108-149`; at HEAD `70d4833ce` `write_error_metadata()` is `:263-306`.
  Frozen rows are not rewritten (Plan Freeze); the symbol is re-verified by name here.
- Nothing reads a sidecar with the artifact validators: `read_chunk_json` is used for the chunk payload
  (`:271`) and no consumer parses `.error.json` (the search found only `test_ingester.py:1671`), so the
  sidecar is a human- and tool-inspection artifact.
- `created_by` stays `"rag_ingester"` in both branches: the sidecar is written by the ingester, not by the
  artifact creator, and `CREATED_BY_BY_TYPE` (`scripts/rag/ingestion/pipeline_utils.py:30-33`) is the
  reader-side allow-list for chunk and crawl artifacts, not for sidecars. Changing it would make the sidecar
  claim a creator that did not write it.
- `artifact_type` is the chunk type because the sidecar describes a failed chunk file: the value is read from
  the constant, and the failure path is reached only from chunk routing (`route()` at `:183`).

## Design decisions
- Import the constants from `scripts/rag/ingestion/pipeline_utils.py` rather than defining sidecar-local
  literals: REQ-006's point is one canonical key set, and a second literal `"1"` is exactly the duplication
  the issue reports.
- Keep the sidecar's own extra keys (`failure_reason`, `timestamp`, conditional `url`, `chunk_index`,
  `source_file`, and the `error` note in the unreadable branch): they are sidecar-specific diagnostic fields,
  not artifact envelope fields, and the row's responsibility is the envelope key, not a key-set collapse.
- Use `ARTIFACT_TYPE_CHUNK` rather than a new sidecar-only artifact type value: a new type value would need a
  `CREATED_BY_BY_TYPE` entry and a reader branch in `scripts/rag/ingestion/pipeline_utils.py`, which is row
  16's file and carries no such responsibility.

## Alternatives considered
- Run `validate_envelope()` over the sidecar before writing it — rejected: the sidecar's `created_by`
  legitimately differs from the artifact creator, so the validator would reject a correct sidecar.
- Drop the conditional keys and always write the full set — rejected: the unreadable branch has no payload to
  read them from, which is why the docstring at `:264-269` documents the conditional presence.

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`
### Procedure
- Extend the `:22` import to `from rag.ingestion.pipeline_utils import ARTIFACT_TYPE_CHUNK, ENVELOPE_SCHEMA_VERSION, read_chunk_json`.
- In both return payloads, insert `"artifact_type": ARTIFACT_TYPE_CHUNK` after `schema_version` and replace
  the `"1"` literal with `ENVELOPE_SCHEMA_VERSION`.
- Extend the `write_error_metadata()` docstring (`:264-269`) to state the key set both branches write, and
  state that `chunk_index` is an integer when present.
### Method
Two payload additions, one import line, and docstring text; the routing and journal logic are untouched.
### Details
- `metadata: dict[str, object]` (`:287`) already accepts mixed value types, so no annotation change is needed.
- The caller at `:183-191` writes the returned dict with `orjson.dumps`, which serializes the added key with
  no further change.
- Key order in the emitted JSON follows the dict literal order, so placing `artifact_type` next to
  `schema_version` keeps the envelope keys grouped in the file.

## Compatibility considerations
- Additive change to a written artifact: existing sidecar files are unaffected, and consumers that iterate
  sidecar keys see one more key. The only test consumer is `test_ingester.py:1663-1674`, which asserts on
  `chunk_index` and is unaffected.
- No DB, tool-schema, or config change.

## Security considerations
N/A: no new input handling. The sidecar contents remain derived from the chunk payload and a fixed reason
string; no new external value enters the payload.

## Rollback considerations
N/A: revert the commit together with row 21's pins.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/rag/ingestion/test_file_routing.py` | sidecar `artifact_type` and integer `chunk_index` pins pass (row 21) |
| Existing sidecar pin | `uv run pytest tests/rag/ingestion/test_ingester.py -k error_sidecar` | unchanged, green |
| Routing suite | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_generation_lifecycle.py` | no new failure |
| Lint/type | `uv run ruff check scripts/rag/ingestion/file_routing.py`; `uv run mypy scripts/rag/ingestion/file_routing.py` | clean |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | the `rag.ingestion.pipeline_utils` import is already permitted by this file's existing import |

## Completion criteria
- Both sidecar branches write `schema_version`, `artifact_type`, `created_by` sourced from the canonical
  constants, plus their diagnostic keys (AC-006).
- `chunk_index` remains an integer when present, and a test pins it (row 21).
- The docstring states the written key set (AC-001).

## Out of Scope
- `tests/rag/ingestion/test_file_routing.py` (row 21).
- `scripts/rag/ingestion/pipeline_utils.py` (row 16) — read-only source of the constants.
- `docs/21_rag/rag_05_04-error-handling-reference.md` (row 31).
- Introducing a new sidecar artifact type (see Alternatives considered).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical-constant import | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 2 | Add `artifact_type` and constant-sourced `schema_version` to both sidecar payloads | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 3 | Update the `write_error_metadata()` docstring | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 4 | Confirm the row 21 pins pass | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |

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
- **Requirement ID**: REQ-006 (one canonical envelope key set across writers and readers, including the error
  sidecar)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/rag/ingestion/file_routing.py`
