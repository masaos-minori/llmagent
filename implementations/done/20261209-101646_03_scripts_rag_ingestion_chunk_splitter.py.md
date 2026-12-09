## Goal
Rewrite the write path of `ChunkSplitter.process_file`: generation-scoped names, manifest, pre-activation validation, atomic pointer activation, and cleanup of only the previous generation after activation.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on the row 1 helpers and the row 21 field. Module size is 27925 B against the 32768 B gate; the heavy logic lives in `pipeline_utils.py` (row 1) and the splitter only orchestrates. If `check_module_size.py` trips, split with `tools/split_module_nodes.py` before commit.
- The skip rule changes (Plan assumptions, corrected 20261209): `is_already_processed(sentinel, force)` at `scripts/rag/ingestion/chunk_splitter.py:278-279` cannot name a generation-scoped file before the chunks exist, so a source is skipped when not forced and `{stem}.active` exists and `validate_generation` passes for it.
- A forced rebuild whose new generation id equals the active id (identical content) rewrites nothing and returns the existing count; this avoids deleting the files that are also the new generation.

## Design decisions
- Sequence (D3): build chunks, compute the id, write every file and the manifest under `.tmp` names, publish the chunk files in descending index order then the manifest, call `validate_generation`, then `write_pointer`, then `cleanup_generation` for the previous id only; any `OSError` or `ChunkFormatError` before the pointer moves removes only this run's new files and re-raises, leaving the previous pointer and files untouched.
- `_prune_stale_chunk_files` (`:317-340`) is replaced by the post-activation cleanup and removed if no caller remains; `_clear_leftover_temp_files` (`:345`) also clears `{stem}-*.manifest.tmp` and `{stem}.active.tmp`.
- `_build_chunk_payload` (`:590-607`) writes `generation_id` and keeps `schema_version` `"1"`, `artifact_type` `chunk`, `created_by` `chunk_splitter`.

## Alternatives considered
Write-ahead prune with rollback was rejected (a deleted generation cannot be restored).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`
### Procedure
- Change `process_file`, `_write_chunk_files`, `publish_chunk_files`, `cleanup_chunk_files`, `_clear_leftover_temp_files`, and the CLI help text (`main()` description of the output name) as above.
- Return the number of chunks of the active generation.
### Method
- The pointer write is the only activation step; no consumer sees a partial generation because consumers read only the generation the pointer names (`select_active_chunk_files`).
### Details
- Keep `publish_chunk_files` and `cleanup_chunk_files` public signatures if tests call them; adapt names inside.
- A crash between publish and activation leaves unreferenced generation files; they are removed by the next run's cleanup of unreferenced generations of the same stem.

## Compatibility considerations
File names in `chunk/` change shape; production has no artifacts. `ingester.py` (row 6) consumes only the active generation.

## Security considerations
Files are written only under `chunk_dir` with names derived from the stem and a validated hex id.

## Rollback considerations
Revert the commit; generation files can be deleted by hand, nothing else persists.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_generation_lifecycle.py`
- `uv run ruff format scripts/rag/ingestion/chunk_splitter.py`; `uv run ruff check scripts/rag/ingestion/chunk_splitter.py`; `uv run mypy scripts/rag/ingestion/chunk_splitter.py`; `uv run radon cc -s scripts/rag/ingestion/chunk_splitter.py` (`process_file` stays at or below B); `uv run python tools/check_module_size.py`

## Completion criteria
- A failed activation leaves the previous pointer and files; a hash mismatch or missing file invalidates the new generation before activation; the previous generation is removed only after activation; the module is within the size gate.

## Out of Scope
Ingestion consumption (row 6), docs, DB.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 7 and 10 documents. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 14 and 15 documents. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-003 (generation-scoped write, validate, activate, cleanup), REQ-001
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`
