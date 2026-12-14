# Chunk envelope values are hardcoded instead of taken from the shared envelope constants

## Priority
Medium

## Summary
`scripts/rag/ingestion/pipeline_utils.py` defines the artifact envelope vocabulary
(`ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE`, `ENVELOPE_KEYS`) and the chunk
reader validates written files against it, but the chunk writer in
`scripts/rag/ingestion/chunk_splitter.py` writes the three envelope values as string literals. Make the
chunk writer use the same constants the reader enforces, so a version or creator change cannot break
the splitter against itself.

## Background
The envelope contract was consolidated in `pipeline_utils.py` and is the validation point the chunk
generation lifecycle depends on: `validate_generation` reads every chunk file through `read_chunk_json`,
which calls `validate_envelope` (`pipeline_utils.py:74-100`). The crawl writer already composes its
envelope from the constants (`scripts/rag/ingestion/crawl_persister.py:31-42`), and the error sidecar
writer does the same (`scripts/rag/ingestion/file_routing.py:287-300`). The chunk writer is the
remaining writer that spells the values out.

## Problem
- `scripts/rag/ingestion/chunk_splitter.py:620-641` (`_build_chunk_payload`) writes
  `"schema_version": "1"`, `"artifact_type": "chunk"`, `"created_by": "chunk_splitter"`.
- `scripts/rag/ingestion/chunk_splitter.py:39-51` imports none of `ENVELOPE_SCHEMA_VERSION`,
  `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE`, or `ENVELOPE_KEYS`, although the same module already
  imports eleven other `pipeline_utils` symbols.
- The values currently agree only because the literals match the constants
  (`pipeline_utils.py:27-33`); nothing enforces that they stay equal. `tools/check_contract_drift.py`
  compares writer and reader *key sets* for an artifact pair (`tools/_contract_manifests.py`,
  `artifact_pairs`; run output 2026-12-15: "No drift found"), so a value change is invisible to it.
- A drift would fail closed but self-inflicted: bumping `ENVELOPE_SCHEMA_VERSION` in
  `pipeline_utils.py:27` makes `validate_envelope` (`:83-86`) reject every chunk the splitter writes,
  and `chunk_splitter.py:569` calls `validate_generation` inside the write path, so
  `ChunkSplitter._write_chunk_files` would delete its own output and raise for every source.
- `CREATED_BY_BY_TYPE` already names the splitter (`pipeline_utils.py:30-33`: `ARTIFACT_TYPE_CHUNK:
  "chunk_splitter"`), so the literal duplicates a value the constant exists to own.

## Reason for Change
- The constants exist to make an envelope change a one-line edit in one module; the literals turn that
  change into a cross-module search, and the failure mode is a run that removes its own output rather
  than a clear error at the edit site.
- The asymmetry is already misleading to readers of the module: `crawl_persister.py` shows the
  intended pattern in the same package, and `file_routing.py` shows it for the chunk artifact type.
- The chunk batch is otherwise about to add or rename payload vocabulary
  (`issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md`), which is exactly the
  moment a value drift is easy to introduce.

## Implementation Intent
Import the envelope constants in `chunk_splitter.py` and build the payload envelope from them, in the
same shape `crawl_persister.py:38-42` uses. Keep `_build_chunk_payload` returning
`dict[str, object]` and keep the payload key order unchanged so written bytes stay byte-identical; this
issue is a reference change, not a format change. No behavior change is expected, so the existing
payload contract tests should pass unmodified.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (`:39-51` imports, `:620-641` payload builder)
- `scripts/rag/ingestion/pipeline_utils.py` (`:27-38` envelope vocabulary; read-only reference)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestChunkPayloadKeyContract`, `:971-1036`)

## Required Changes
- Add `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE`, `ENVELOPE_SCHEMA_VERSION` to the existing
  `pipeline_utils` import block in `chunk_splitter.py`.
- Replace the three literals in `_build_chunk_payload` with those constants.
- Confirm the written chunk bytes are unchanged (`git diff` on a chunked sample, or a byte-level test
  assertion) before and after the change.

## Constraints
- Byte-for-byte output equality is the acceptance gate: chunk content feeds
  `compute_chunk_generation_id` (`pipeline_utils.py:115-127`) only through metadata and triples, but a
  reordered or re-keyed payload changes manifest hashes and forces a generation swap.
- `validate_envelope` (`pipeline_utils.py:74-100`) is the reader side of the contract and must not be
  weakened to accept the writer's literals.
- The import direction is already valid: `chunk_splitter.py` depends on `pipeline_utils`, never the
  reverse, so no `.importlinter` contract changes (package-level contracts, `.importlinter:44-48`).

## Acceptance Criteria
- `chunk_splitter.py` contains no literal `"schema_version"`, `"artifact_type"`, or `"created_by"`
  value in a payload it writes.
- `rg -n 'ENVELOPE_SCHEMA_VERSION|ARTIFACT_TYPE_CHUNK|CREATED_BY_BY_TYPE' scripts/rag/ingestion/chunk_splitter.py`
  returns the import and the three uses.
- Chunk output bytes for a fixed source are unchanged; `uv run pytest tests/rag/ingestion -q`,
  `uv run python tools/check_contract_drift.py`, and `PYTHONPATH=scripts uv run lint-imports` stay green.

## Testing Expectations
- Run `tests/rag/ingestion/test_chunk_splitter.py::TestChunkPayloadKeyContract` and
  `tests/rag/ingestion/test_generation_lifecycle.py` unchanged: both must pass, which is the proof the
  reference change did not alter output.
- Add one assertion that the payload's envelope values equal the `pipeline_utils` constants, so a
  future constant change is caught by a test rather than by a failed generation validation.

## Documentation Impact
- No documentation change is required by the code edit itself. If a doc names the envelope values for
  chunk artifacts, it must point at the constants in `pipeline_utils.py` rather than restate the
  values, per `skills/DESIGN.md` "Avoid implementation-reference duplication".

## Out of Scope
- Changing `ENVELOPE_SCHEMA_VERSION`, `CREATED_BY_BY_TYPE`, or any envelope value itself.
- The `ChunkJsonRaw` type and `is_already_processed`, tracked in
  `issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md`.
- The `.tmp` temp-suffix literals and the `keep=""` sentinel, tracked in
  `issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md`.
- Crawl-side envelope construction (`crawl_persister.py`), which already uses the constants.

## Dependencies
- Related: `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md` (same payload
  builder, different concern) and
  `issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md` (same write path, filename
  vocabulary). Landing 002 first keeps that issue's diff to file names only.

## Unresolved Questions
- 不明: whether the maintainers want the chunk writer to keep an explicit `created_by` string for
  on-disk readability even after importing the constants. The value is identical either way.

## AI Implementation Instruction
Import three constants, replace three literals, change nothing else in `_build_chunk_payload`. Verify
byte-identical chunk output before declaring completion, and do not touch the reader or the manifest
builder.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004502
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/pipeline_utils.py`, `tests/rag/ingestion/test_chunk_splitter.py`
