## Goal

Add the failing-write and no-failure sidecar tests to `tests/rag/ingestion/test_file_routing.py` (recorded failing against the current code first) and move its builder calls to the renamed method (REQ-002, REQ-006, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159`: superseded — the file was edited by the ingestrev001 batch `20261218-101924` (its seq 06 added `tests/rag/ingestion/test_chunk_read_once.py`; this file itself was not touched); the anchors still hold: payload fixture `_write_chunk_payload` at `:41`; the builder test class TestWriteErrorMetadata at `:52` with its `_metadata` helper calling `router.write_error_metadata(path, "parse_failed")` at `:56` (the plan's recorded call site) and the sidecar content/key/`chunk_index`-type/empty-`source_file`/unreadable-payload assertions from `:58` on; `TestRouteSidecar` at `:97` with `test_sidecar_written_next_to_failed_file` running `router.route([], [(path, "validation_failed")])` over the `registered`/`chunk`/`failed` layout under `tmp_path` — the fixture style the new route-level tests reuse. Landed 20261218: the builder test class name followed the rename and landed as `TestBuildErrorMetadata`, so the class-name cites above are the pre-rename anchors.
- Journal assertions read the journal file `route()` writes for this layout (the `_journal_lines` helper of `tests/rag/ingestion/test_ingestion_summary.py` shows the parse pattern); re-anchor the journal path resolution against `route()` at implementation time.
- Write-failure injection must target only the sidecar: patch `pathlib.Path.write_bytes` to raise `OSError` when the target name ends in `.error.json` — the journal is appended through `append_journal_entry` (not `write_bytes`), so the journal write and the move stay real (re-verified 20261218 at HEAD: the sidecar write at `scripts/rag/ingestion/file_routing.py:204` is the only `write_bytes` call in the failed path).
- Landing order (plan Dependencies): Phase 2 tests land before seq 01's Phase 3 changes; the failing-write test is recorded failing against the current code (no `sidecar_error` field yet — plan step 2 "record that the failing-write test fails"); it turns green with seq 01. The rename edit lands with seq 01 (plan step 3).
- Cross-batch: among the ingestrev plans this file is edited only by this plan (plan Assumptions); the ingestrev008 batch's seq 02 references this file's assertions but does not edit it.

## Design decisions
- `test_sidecar_write_failure_is_reported_and_file_still_moves` (new) in `TestRouteSidecar`: with the patched write, `route()` does not raise, `failed/` holds the chunk, the `RoutingResult` for the attempt has `sidecar_error` set and status `MOVED`, and the journal line carries a `sidecar_error` key (REQ-006 first half).
- `test_sidecar_success_leaves_error_field_unset` (new): the same fixture without the patch yields `sidecar_error is None` and a journal line without the key (REQ-006 second half).
- Rename-only edits: `_metadata` calls `build_error_metadata` (new name owned by seq 01; cited here without re-declaring it); the content assertions themselves stay unmodified (plan REQ-006: "the existing sidecar content ... tests pass with the renamed call").
- Mutation evidence for plan REQ-007 is run at plan Phase 3 against `scripts/rag/ingestion/file_routing.py` (remove the `except OSError` in `_write_error_sidecar`; drop the conditional journal key): each must witness the failing-write test or the journal assertion failing, then be reverted.

## Alternatives considered
- Patching `FileRouter._write_error_sidecar` itself for the failure test: rejected — the point is that a real `OSError` from the filesystem path is reported; patching the seam would test the seam, not the behavior.

## Implementation
### Target file
`tests/rag/ingestion/test_file_routing.py`

### Procedure
- Plan Phase 2: add both tests per Design decisions and record the failing-write test's failure against the current code as the baseline.
- Plan Phase 3 (together with seq 01): switch `_metadata` to the renamed call; the new tests go green.
- Do not modify the content/key assertions of the builder test class or the existing sidecar test bodies.

### Method
- Run `uv run pytest tests/rag/ingestion/test_file_routing.py -q` at each phase; run the two mutation checks after Phase 3 and record results.

### Details
- Suite delta is +2 tests recorded against the directory baseline (591 collected measured 20261218 after the landed batches and the 114349 additions; the generation-time baseline was 563) for the plan's AC-7 count delta.

## Compatibility considerations
- `tests/rag/ingestion/test_ingestion_summary.py` stays unmodified and green, including its global `shutil.move` patches (plan REQ-001/REQ-004 kept-tests row).
- The recorded Phase 2 failure of the failing-write test is the plan's expectation, not a defect (plan step 2).

## Security considerations
N/A: test-only change (tmp_path fixtures).

## Rollback considerations
N/A: revert the commit (seq 01 reverts with it for the rename).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_file_routing.py` | failing-write and success tests | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Recorded red in Phase 2, green with seq 01 (AC-3) |
| Mutation evidence | plan REQ-007 | flip each named mutation in `file_routing.py`, run, revert | Each witnessed failing; recorded (AC-4) |
| Gates | Static | `uv run ruff check` | Green |

## Completion criteria
- With the sidecar write failing, the file still moves, the result carries `sidecar_error`, the journal carries the key, and nothing raises; without failure both stay unset; the builder tests use `build_error_metadata` and their assertions are unchanged (AC-2, AC-3, AC-4).

## Out of Scope
- The production extraction (seq 01); `test_ingester.py`'s rename (seq 03); `test_ingestion_summary.py` (kept unmodified); the docs (seq 04/05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Red-first: 2 new TestRouteSidecar tests recorded failing (no sidecar_error field), green after seq 01; directory 593 passed; both mutations (remove except OSError; drop conditional journal key) witnessed failing and reverted |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | Red-first: 2 new TestRouteSidecar tests recorded failing (no sidecar_error field), green after seq 01; directory 593 passed; both mutations (remove except OSError; drop conditional journal key) witnessed failing and reverted |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Red-first: 2 new TestRouteSidecar tests recorded failing (no sidecar_error field), green after seq 01; directory 593 passed; both mutations (remove except OSError; drop conditional journal key) witnessed failing and reverted |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 04/05 |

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
- **Requirement ID**: `REQ-002` (renamed call); `REQ-006` (failing-write and success tests); `REQ-007` (mutation survivor tests if needed)
- **Source issue**: issues/20261214-215053_ingestrev009_error-metadata-write-observability.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180831_ingestrev009_error-metadata-write-observability.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121230
- **Related target files**: `tests/rag/ingestion/test_file_routing.py`
