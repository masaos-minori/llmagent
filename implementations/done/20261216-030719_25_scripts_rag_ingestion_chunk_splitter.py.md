## Goal

- Split `scripts/rag/ingestion/chunk_splitter.py`'s multi-line `rag.exceptions` import so `IngestionFailureReason` comes from `rag.enums` while `ChunkFormatError` and `PipelineValidationError` still come from `rag.exceptions`, with no usage-site change (REQ-007).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:31-35` is `from rag.exceptions import (` / `    ChunkFormatError,` / `    IngestionFailureReason,` / `    PipelineValidationError,` / `)`, immediately above `from rag.ingestion.chunk_english import ChunkEnglishMixin` at `:36`.
- Verified at HEAD 146f02001: this file is the tenth `IngestionFailureReason` importer: the `rg -n "IngestionFailureReason" scripts tests` scan returns 9 matching lines, and the tenth is this multi-line block, whose names one per line `rg` over import lines does not report (Plan `## Adversarial Verification` consumer scan).
- the split rule for this unit: `rag.enums` sorts before `rag.exceptions` under isort (`pyproject.toml:110`), so the new line is the first rag import in the block
- This file's own chunking behavior is untouched: the enum is used only when a chunk failure is reported, and those call sites stay byte-identical (Plan row responsibility).

## Design decisions

- Collapse the parenthesised import to two names rather than keeping the multi-line form: with `IngestionFailureReason` removed, the remaining pair fits on one line, and a single line is what every sibling ingestion module uses (Plan row evidence, `## Adversarial Verification` consumer scan).
- Add `from rag.enums import IngestionFailureReason` as its own line rather than folding it into a sibling import: this file imports no other `rag.enums` name, so there is nothing to merge with (Plan row responsibility).

## Alternatives considered

- Keep the multi-line form with three names and re-point only one: impossible - a name can come from only one module, and `rag.exceptions` no longer declares it after seq 24.
- Leave the import dangling and let commit 3's test run catch it: rejected - the Plan's `AC-4` requires `rg -n "from rag\.exceptions import [^)]*IngestionFailureReason" scripts tests` to return no match, and a dangling import also fails `mypy`.

## Implementation

### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure

1. Re-locate the parenthesised import by its three names after `piprev004` phase 6 landed (Plan Phase 1).
2. Insert `from rag.enums import IngestionFailureReason` above it and rewrite the block as `from rag.exceptions import ChunkFormatError, PipelineValidationError` (Plan Phase 4, REQ-007).
3. Confirm no usage site, string literal, or failure-reason value changes in the file (Plan row responsibility).
4. Run `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q`, `uv run ruff check scripts/rag/ingestion`, and `uv run mypy scripts` (Plan Phase 4 gate list).

### Method

- One import line added and one multi-line import collapsed to a single line; no body edits.

### Details

- `ChunkJapaneseMixin` and `ChunkEnglishMixin` share the enum through this module's failure paths, so the mixin files need no edit: they do not import the enum themselves (Plan row evidence - the ten importers are the six production modules and four test modules).
- The third-party boundary the rag block starts below is the `sudachipy` dictionary import at `:29`; the new line stays inside the rag block (Plan row evidence).

## Compatibility considerations

- `ChunkFormatError` and `PipelineValidationError` keep their home in `rag.exceptions`, so the file's exception handling is unchanged (Plan row evidence).

## Security considerations

- The failure reasons this module reports keep their enum values, so recorded failure rows are unaffected (Plan REQ-007, AC-4).

## Rollback considerations

- Reverting commit 3 restores the three-name parenthesised import together with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "from rag\.exceptions import [^)]*IngestionFailureReason" scripts/rag/ingestion/chunk_splitter.py` returns no match, and `rg -n "^from rag\.enums import IngestionFailureReason" scripts/rag/ingestion/chunk_splitter.py` returns one match (AC-4).
- `uv run ruff check scripts/rag/ingestion/chunk_splitter.py` reports no isort finding, and `git diff -- scripts/rag/ingestion/chunk_splitter.py` touches only the import region (AC-4).
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` is green with the collected count recorded in Plan Phase 1 (seq 32, Plan Phase 1 baselines).

## Completion criteria

- The splitter imports `IngestionFailureReason` from `rag.enums` and its two exception names from `rag.exceptions` on one line, with no usage-site change (REQ-007; AC-4).

## Out of Scope

- the chunking algorithms and their failure reporting logic; `scripts/rag/ingestion/chunk_english.py` and `chunk_japanese.py`, which import no enum; the enum declaration (seq 23).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the parenthesised import after `piprev004` phase 6 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence executed in piprev013 commits d583ba334 |
| 2 | Add the `rag.enums` import and collapse the `rag.exceptions` block to one line | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-4 executed in piprev013 commits d583ba334 |
| 3 | Run the splitter tests, ruff, and mypy | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-4 executed in piprev013 commits d583ba334 |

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
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`

## Execution Result (2026-12-16)
- Verified and executed in Commit 3 (d583ba334): the multi-line import measured at `:31-35` as cited; it splits into `from rag.enums import IngestionFailureReason` plus `from rag.exceptions import ChunkFormatError, PipelineValidationError`, ordered `rag.enums` before `rag.exceptions` under the enabled isort config. The usage sites the row cites (`:93,103,106-118`) are untouched - the diff for this file is the import block only (AC-4).
