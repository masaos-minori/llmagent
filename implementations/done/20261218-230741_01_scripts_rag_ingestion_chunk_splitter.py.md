## Goal

Remove the full source parse from the already-chunked skip branch of `ChunkSplitter.process_file` in `scripts/rag/ingestion/chunk_splitter.py` (REQ-001), rename the helper to return the validated generation id (REQ-002), and make the skip record name the stem and generation id in its message text (REQ-003), pinned by the companion tests (REQ-004, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — the skip branch of `process_file` (`:283-290`), the helper that was named _generation_is_active at `:324`, renamed and retyped to `_active_generation_id(stem) -> str | None`, and its other caller in `_write_chunk_files` (`:538`).
- Companion test file: `tests/rag/ingestion/test_chunk_splitter.py` — the new `TestSkipPath` (new) class (Plan row 2, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the skip branch reads the whole source only to log `chunk_doc.url` via `extra=` at `chunk_splitter.py:284-289`; `_read_source_data` (`:460`) already logs `ERROR "skip <name>: <error>"` when the read fails, so the Issue's "silent case" premise is false and the Plan's Step 2 correction stands; the helper that was named _generation_is_active at `:324` returned `bool` and had exactly two callers (`:283`, `:538`); the shared formatter serializes only known keys, so the `url` extra is not observable in the JSON log (`docs/21_rag/rag_05_03-logging.md:49`, re-verified after its post-freeze change); no test asserts the skip record (`skip (already chunked)` appears only in the source).
- `check_evidence_freshness.py` flagged `docs/21_rag/rag_05_03-logging.md` and `scripts/rag/ingestion/pipeline_utils.py` as changed since the evidence revision; both re-verified above; no Plan correction needed.
- UNK-01 trade-off accepted as recommended: dropping the parse removes the per-run ERROR for an unreadable artifact that still has a valid active generation; its chunks remain valid and the artifact is read (and reported) whenever the stage needs it (`force=True` or no active generation). UNK-02/UNK-03 stay owner questions; classification is unchanged.
- Landing order: the Plan's Scope Dependency places this Plan after chunkrev007 (whose seq 01 procedure edits the digest statements in `_write_chunk_files`, the helper's other caller). Cross-plan overlap on this file (11 Frozen Plans); `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 8. Sequencing dependency, not a conflict.

## Design decisions

- Drop the parse (Plan UNK-01 recommendation): the skip decision needs only the pointer and generation validation, not the source file; the skip record's identity shifts from the unobservable `url` extra to message-text stem plus generation id (REQ-003).
- The helper returns the validated active generation id or `None`, keeping its existing WARNING for an invalid generation (REQ-002).

## Alternatives considered

N/A: keeping the parse and logging explicitly is the recorded alternative in the Plan (costs a full read per unchanged source per run); rejected per UNK-01 recommendation.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Run the baseline: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` with the classification tests green (Plan phase 1).
2. Before editing the code, add the companion `TestSkipPath` (new) (see Companion test files) (Plan phase 2 order: tests and branch in one phase; write the test first so (a) drives the shape).
3. Rename the helper that was named _generation_is_active at `:324` to `_active_generation_id(self, stem: str) -> str | None`, returning the validated active generation id or `None` when the pointer is absent or validation fails; keep the existing WARNING for an invalid generation (REQ-002).
4. Rewrite the skip branch (`:283-290`): `generation_id = self._active_generation_id(src_path.stem)`; when not `None`, log `logger.info("skip %s (already chunked, generation %s)", src_path.stem, generation_id)` — format arguments, no `extra=`, no `_read_source_data` call — and return 0; when `None`, fall through to the rebuild path as today (REQ-001, REQ-003).
5. Update the `_write_chunk_files` condition at `:538` to use `self._active_generation_id(stem)` (the condition already compares `read_pointer(...) == generation_id`; keep its meaning) (REQ-002).

### Method

One helper rename and return-type change, one branch rewrite, one condition update; classification, return values and every written artifact unchanged (REQ-001).

### Details

When the pointer exists but validation fails, the helper warns and returns `None`, so the rebuild path proceeds exactly as today; an invalid source file with a valid active generation now skips without any read (companion test (b) pins the classification).

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: Add `TestSkipPath` (new) using the existing `_CaptureHandler` (`:1727`) (Plan Tests): (a) first run writes a generation; second run with `force=False` and `read_crawl_json` patched to raise emits exactly one INFO skip record whose message text names the stem and the generation id, with no ERROR record and no source read; (b) a source whose crawl file has become invalid JSON while its generation stays active is classified `skipped` by `run_all` and the run does not fail (REQ-004). Keep `TestRunAllAndMainExitStatus` (`:1854`), `TestGenerationScopedLayout` (`:2081`) and the classification and layout tests unmodified (REQ-004c).
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` green; two mutation checks with evidence recorded and restore: restoring the `_read_source_data` call on the skip branch fails (a); returning `True` instead of the id from the helper fails the record assertion (REQ-006, AC-3).

## Compatibility considerations

Skip classification, `process_file`'s return value and all written artifacts unchanged (REQ-001); the one behavior delta is the accepted loss of the per-run ERROR for an unreadable-but-actively-generated source (Assumptions, UNK-01). The skip record gains message-text identity; no consumer of the old record exists (Plan Background).

## Security considerations

N/A: internal control-flow change; no I/O contract change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green; both mutation results recorded (AC-3).
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (Plan phase 4).

## Completion criteria

- AC-1: the skip branch performs no read and builds no `ChunkDocument`; classification and return values unchanged.
- AC-2: the helper is `_active_generation_id` (new) returning `str | None`; the write-path condition keeps its meaning.
- AC-3: the skip record names stem and generation id; tests (a)/(b)/(c) green; mutations fail as stated.

## Out of Scope

The cost of `validate_generation` on the skip path (documented behavior), separate classification for a missing source file (UNK-03), counting an unreadable source with an active generation as `failed` (UNK-02), the discard-record contract and formatter limitation, and any chunk, manifest or pointer behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-093841 | 20261219-093841 | Test-first order kept. the helper formerly named _generation_is_active renamed to `_active_generation_id(self, stem) -> str or None` (`:320`), returns the validated active generation id or None, existing WARNING kept. Skip branch (`:273`, procedure cited `:283-290`, stale by 11 lines) performs no read and builds no `ChunkDocument`: format-argument INFO message naming the stem and the generation id, no `extra=`. Write-path condition (`:549`) is `if self._active_generation_id(stem) == generation_id:`, same meaning. Classification and return values unchanged. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py`) | Completed | 20261219-093841 | 20261219-093841 | `TestSkipPath` added with `_CaptureHandler`: (a) second run with `force=False` and `read_crawl_json` patched to raise emits exactly one INFO record naming the stem and the generation id with no ERROR record (pins the no-read branch); (b) a source that became invalid JSON while its generation stays active is classified `skipped` by `run_all` (2 passed). Mutation evidence with restore: re-inserting the `_read_source_data` call on the skip branch fails (a); returning `True` instead of the id from the helper fails both tests (2 failed); restored, 2 passed. `TestRunAllAndMainExitStatus` and `TestGenerationScopedLayout` unmodified. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-093841 | 20261219-093841 | mypy and ruff clean on the file; `check_module_size` clean; full gate run green once for the run unit, `tests/rag/ingestion` 631 passed. The accepted behavior delta is the lost per-run ERROR for an unreadable source whose generation stays active (UNK-01 recommendation). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-093841 | 20261219-093841 | Documentation is the seq 03 procedure's row; the wording of the added docs sentence agrees with this message text (stem and generation id, no source read). |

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
- **Requirement ID**: `REQ-001` (no read on skip), `REQ-002` (helper rename and result), `REQ-003` (skip record message); via the companion row also `REQ-004` (skip tests), `REQ-006` (mutation evidence)
- **Source issue**: issues/20261215-004508_chunkrev008_skip-path-reparse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185925_chunkrev008_skip-path-reparse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-230741
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
