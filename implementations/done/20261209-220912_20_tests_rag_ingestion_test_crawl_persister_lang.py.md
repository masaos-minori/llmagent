## Goal

Add the constant-sourced envelope-emission pin for both crawl writers, so the emitted envelope keys are
compared against the canonical constants instead of a locally duplicated literal set (REQ-006 single canonical
envelope key set).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/rag/ingestion/test_crawl_persister_lang.py`: one new test in `TestCrawlEnvelope` (`:65-117`) that
  asserts the written payload carries exactly the four `ENVELOPE_KEYS` entries, with `artifact_type` and
  `created_by` read from `ARTIFACT_TYPE_CRAWL` and `CREATED_BY_BY_TYPE`, for both the local-file writer and
  the HTTP writer.
- No existing pin is modified: `test_local_file_payload_carries_the_envelope` (`:82-90`),
  `test_http_payload_carries_the_envelope` (`:92-100`), and `test_generation_id_follows_the_content`
  (`:102-117`) stay as they are.

## Assumptions
- Re-verification at HEAD `70d4833ce` refutes the frozen row's premise that writer emission needs a first
  pin: `TestCrawlEnvelope` already asserts all four keys for both writers and that the strict reader accepts
  the written payload (`:74-80`). The Plan records this in REQ-006 and its Blocker Log (owner-approved
  residual-pin scoping). The residual gap is that the class compares against its own literal `_ENVELOPE`
  mapping (`:68-72`), which duplicates `ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CRAWL`, and
  `CREATED_BY_BY_TYPE` in `scripts/rag/ingestion/pipeline_utils.py:26-36`.
- Frozen row 20 cites only "existing payload pattern" as evidence, so no stale line citation is inherited.
- The module already imports `read_crawl_json` from `rag.ingestion.pipeline_utils` (`:16`), so adding the
  envelope constants to that import line needs no new path or conftest change.

## Design decisions
- Add a new test instead of rewriting `_assert_envelope()` to use the constants: the existing helper is shared
  by three green pins, and changing its literals would move three pins' meaning while row 17 verifies the
  writer and row 16 changes the reader. A new pin adds the constant-sourced comparison without touching them.
- Assert the exact envelope-key intersection (`set(payload) & set(ENVELOPE_KEYS) == set(ENVELOPE_KEYS)`)
  instead of the full payload key set: the crawl domain key set is a separate contract owned by
  `scripts/rag/ingestion/pipeline_utils.py`, and restating it here would create the same duplication this row
  removes.
- Read `artifact_type` and `created_by` expectations from `ARTIFACT_TYPE_CRAWL` and `CREATED_BY_BY_TYPE`:
  a writer that drifts to a different creator string must fail against the same mapping the reader checks.

## Alternatives considered
- Delete the local `_ENVELOPE` literal and rewrite the helper — rejected: it edits three passing pins for a
  stylistic gain and would hide a real regression in a refactor diff.
- Assert `set(payload)` equals a locally listed crawl domain set plus `ENVELOPE_KEYS` — rejected: it
  duplicates the domain key set in a test module (see Design decisions).
- Add the pin to `tests/rag/ingestion/test_pipeline_utils_strict.py` (row 19's file) — rejected: that module
  pins the readers; writer emission belongs with the writer's module.

## Implementation
### Target file
`tests/rag/ingestion/test_crawl_persister_lang.py`
### Procedure
- Extend the `:16` import to `from rag.ingestion.pipeline_utils import (ARTIFACT_TYPE_CRAWL, CREATED_BY_BY_TYPE, ENVELOPE_KEYS, read_crawl_json)`.
- Add `test_written_envelope_keys_come_from_the_canonical_constants` (new) to `TestCrawlEnvelope`: write one payload
  through `CrawlPersister.save_http(...)` and one through `crawler.crawl_file(..., "en")` using the module's
  existing `_config(tmp_path)` and `_ENGLISH_FIXTURE` helpers, then for each written file assert the
  envelope-key intersection, `payload["artifact_type"] == ARTIFACT_TYPE_CRAWL`, and
  `payload["created_by"] == CREATED_BY_BY_TYPE["crawl"]`.
- Assert the same values for both writers in one test, so a divergence between the two writers fails here.
### Method
One new test function and one import-line extension; reuse the module's existing fixtures.
### Details
- `save_http()` returns `None` for skip branches, so call it with a fresh `rag_src_dir` per writer, as
  `test_http_payload_carries_the_envelope` already does (`:92-100`).
- The two writers write into `tmp_path / "rag-src"`; read the payload with the module's
  `_read_written_json()` helper (`:58-62`), which already asserts exactly one written file.

## Compatibility considerations
- Test-only file; additive coverage only.
- The pin constrains future edits: the crawl writers' `created_by` value is pinned to the reader-side mapping
  rather than to an independent literal.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit. No production change is paired with it, because the emission already exists (row 17).

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pin | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -k canonical_constants` | passes |
| Existing envelope pins | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -k Envelope` | unchanged, green |
| Mutation check | change `CREATED_BY_BY_TYPE["crawl"]` in `scripts/rag/ingestion/pipeline_utils.py` locally, run the new pin, then revert | the new pin fails while the literal-comparing pins pass, which is the duplication the row removes |
| Crawl suite | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py` | no new failure |
| Lint | `uv run ruff check tests/rag/ingestion/test_crawl_persister_lang.py` | clean |

## Completion criteria
- A crawl writer that drops or renames a canonical envelope key, or that reports a `created_by` outside
  `CREATED_BY_BY_TYPE`, fails this module (AC-006).
- Both crawl writers are covered by the new pin, not only the HTTP writer.
- All pre-existing pins in the module stay green.

## Out of Scope
- `scripts/rag/ingestion/crawl_persister.py` (row 17) and `scripts/rag/ingestion/pipeline_utils.py` (row 16).
- `tests/rag/ingestion/test_pipeline_utils_strict.py` (row 19).
- Removing the literal `_ENVELOPE` mapping from `TestCrawlEnvelope` (see Alternatives considered).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical-constant import | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 2 | Add the constant-sourced envelope-emission pin for both writers | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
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
- **Requirement ID**: REQ-006 (one canonical envelope key set across writers and readers)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/rag/ingestion/test_crawl_persister_lang.py`
