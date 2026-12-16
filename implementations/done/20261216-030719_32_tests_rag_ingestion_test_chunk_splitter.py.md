## Goal

- Split `tests/rag/ingestion/test_chunk_splitter.py:18` so `IngestionFailureReason` comes from `rag.enums` while `PipelineValidationError` still comes from `rag.exceptions`, with no assertion change (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:18` is `from rag.exceptions import IngestionFailureReason, PipelineValidationError`, the first line of a rag import block that continues with `rag.ingestion.chunk_japanese` (`:19`), `rag.ingestion.chunk_splitter` (`:20`), `rag.ingestion.pipeline_utils` (`:21`), `rag.models_data` (`:22`), and `rag.utils` (`:23`).
- This file is the commit 3 counterpart of `scripts/rag/ingestion/chunk_splitter.py` (seq 25), which imports the same three-way mix in a parenthesised block; the split shape is the same (Plan rows 25 and 32).
- `PipelineValidationError` stays in `rag.exceptions` - the Frozen `piprev004` Plan `REQ-007` deletes `EmbeddingSchemaError`, `SearchQueryError`, and `UnknownMetadataError`, not this class (Plan row evidence, `piprev004`).

## Design decisions

- Split rather than re-point the whole line: the two names have different homes after commit 3, and keeping them on one line would import a name `rag.exceptions` no longer declares (Plan row responsibility).
- Land it in commit 3 with the production split so the test run in that commit proves both halves moved together (Plan Release unit 3 reason).

## Alternatives considered

- Import only `IngestionFailureReason` and reference the error by string match: rejected - it changes assertions, which `AC-8` forbids.
- Leave the file unchanged and let `pytest` fail at collection: rejected - commit 3's gate list runs `uv run pytest tests/rag/ingestion -q`.

## Implementation

### Target file
`tests/rag/ingestion/test_chunk_splitter.py`

### Procedure

1. Re-locate the import block by content (Plan Phase 1) and record the file's collected count.
2. Insert `from rag.enums import IngestionFailureReason` above `:18` and rewrite `:18` as `from rag.exceptions import PipelineValidationError` (Plan Phase 4, REQ-007).
3. Confirm the chunking and validation assertions are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` and `uv run ruff check tests/rag/ingestion` (Plan Phase 4 gate list).

### Method

- One line added and one two-name line reduced to one name; no body edits.

### Details

- `ChunkJapaneseMixin` and `ChunkSplitter` come from the production files this Plan rewires in seq 25; their public names are unchanged, so only the enum's line moves here.
- `rag.enums` sorts before `rag.exceptions` and both before `rag.ingestion`, so the two lines stay adjacent at the top of the rag block (Plan row evidence).

## Compatibility considerations

- No closed Plan targets this file, so the recorded positions hold until commit 3 (Plan row evidence).

## Security considerations

- The validation-error and failure-reason vocabularies the test asserts are unchanged (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the single two-name import line (Plan Release unit 3 reason).

## Validation plan

- `rg -n "from rag\.exceptions import [^)]*IngestionFailureReason" tests/rag/ingestion/test_chunk_splitter.py` returns no match, and the `rag.enums` line returns one match (AC-4).
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` is green with the collected count recorded in Plan Phase 1 plus zero (Plan Phase 1 baselines, AC-8).

## Completion criteria

- The splitter test imports the enum from `rag.enums` and `PipelineValidationError` from `rag.exceptions`, with unchanged assertions (REQ-007; AC-4).

## Out of Scope

- the chunk-splitting assertions and tokenizer fixtures; the production splitter (seq 25); the exception-class deletions `piprev004` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and record the collected count | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Split the import so the enum comes from `rag.enums` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the splitter tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4, AC-8 executed in piprev013 commits d583ba334 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`

## Execution Result (2026-12-16)
- Verified at `:18` as cited and executed in Commit 3 (d583ba334): the pair import splits so `PipelineValidationError` still comes from `rag.exceptions`; the module's tests pass unchanged.
