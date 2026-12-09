## Goal

Confirm that both crawl writers already emit the canonical envelope key set and record that no
`crawl_persister.py` edit is required; the emission pin lives in row 20 (REQ-006 single canonical envelope
key set).

## Scope
**Release unit**: N/A: not part of a release unit

- Verification of `scripts/rag/ingestion/crawl_persister.py`: `_crawl_envelope()` (`:29-44`) builds the four
  envelope keys, `save()` merges them at `:91`, and `save_http()` merges them at `:156`.
- No edit expected in this file.

## Assumptions
- Re-verification at HEAD `70d4833ce` refutes the frozen row's premise ("Crawl writer emits none while the
  chunk writer emits all three"): both crawl writers emit all four canonical keys, which the Plan records in
  REQ-006 and in its Blocker Log (owner-approved residual-pin scoping).
- The frozen row's "all three" wording predates `generation_id` becoming part of the canonical set; the
  authoritative canonical set is the four-key `ENVELOPE_KEYS` in
  `scripts/rag/ingestion/pipeline_utils.py:34-36` (Plan Design "Canonical envelope").
- Frozen row 17 cites `crawl_persister.py:73-80`, `:131`; at HEAD the emission sites are `:95-107` and
  `:157-171`. Frozen rows are not rewritten (Plan Freeze); the symbols are re-verified by name here.
- The emission is already pinned by `TestCrawlEnvelope` in
  `tests/rag/ingestion/test_crawl_persister_lang.py:65-115`, which also asserts the strict reader accepts the
  written payload (row 20 confirms it).

## Design decisions
- No edit: the AC-006 requirement here is that the writer emits the canonical keys and that the emission is
  pinned, both already true. Introducing a helper refactor in this file would move code that row 16's reader
  contract already depends on, without closing a finding.
- The envelope is built by one helper (`_crawl_envelope()`) rather than per-writer literals, so the two
  writers cannot diverge; the verification asserts both call it (`:91`, `:156`).

## Alternatives considered
- Move the envelope keys into a shared writer helper used by both the crawl and chunk writers — rejected: the
  chunk writer's generation id is computed from different inputs (`scripts/rag/ingestion/chunk_splitter.py`),
  and neither file is a shared-helper target of this Plan.
- Change `created_by` to a constant literal in the payload dicts instead of reading `CREATED_BY_BY_TYPE` —
  rejected: the mapping constant is the single source that `validate_envelope` checks against.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`
### Procedure
- Read `_crawl_envelope()` and both payload literals and confirm the four canonical keys are written by each
  writer, each sourced from `ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CRAWL`, and `CREATED_BY_BY_TYPE`.
- Make no change unless a writer is found missing a key at implementation time; if so, record it in this
  document's Blocker Log before editing.
### Method
Verification row; no edit expected.
### Details
- The writers import the envelope constants lazily inside the functions (`:33-38`, `:53`), which is existing
  style in this module and not a drift item.
- `CrawlJsonPayload` (`scripts/rag/ingestion/pipeline_utils.py`) types the payload, so a missing envelope key
  is a mypy error rather than a runtime surprise.

## Compatibility considerations
N/A: no edit; an existing writer contract is verified, not changed.

## Security considerations
N/A: no change to input or network handling. The generation id is a content digest, which the row 20 pins
already assert changes with content.

## Rollback considerations
N/A: revert the commit (no change expected).

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Writer emission pin | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -k Envelope` | green (row 20 confirms the pins) |
| Writer-to-reader flow | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -k crawl` | written payloads read without rejection after row 16 |
| Crawl suite | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py` | no new failure |

## Completion criteria
- Both crawl writers emit `schema_version`, `artifact_type`, `created_by`, `generation_id` (AC-006).
- The emission is pinned by a test that fails if any key is dropped (row 20).
- `crawl_persister.py` is unchanged.

## Out of Scope
- `scripts/rag/ingestion/pipeline_utils.py` (row 16).
- `tests/rag/ingestion/test_crawl_persister_lang.py` (row 20).
- `scripts/rag/ingestion/chunk_splitter.py` — read-only reference for the chunk writer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify both crawl writers emit the four canonical envelope keys | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 2 | Confirm the row 20 emission pins pass | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: REQ-006 (one canonical envelope key set across writers and readers)
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
