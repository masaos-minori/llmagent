## Goal

Add `TestDiscardOwnership` (new) to `tests/rag/ingestion/test_chunk_splitter.py`: pin the reset boundary and the documented direct-call accumulation before the ownership move, and pin the ownership shape after it (REQ-004), with the two mutation checks recorded here (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `tests/rag/ingestion/test_chunk_splitter.py` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: `TestDiscardLogging` (`test_chunk_splitter.py:1738`) asserts discard numbers but nothing tests the `_build_chunk_list` reset boundary or a direct `_chunk_code` pair's accumulation; `TestCodeChunkSizeBound` calls `_chunk_code` directly and must stay unmodified (REQ-004).
- Contract being pinned (Plan Background): totals are valid only between `_build_chunk_list` and the `process_file` report; a directly called chunker accumulates across calls. The tests pin exactly this documented boundary, not per-method independence (Plan Step 2 correction).
- Sequencing: this row is a Plan target row (not a companion: two other rows name this test file). Boundary and accumulation tests run green against the current code in phase 1; the ownership test (no counter attributes on `ChunkEnglishMixin`, both counters declared on `ChunkSplitter`) is added in phase 2 after the seq 01/02 edits (Plan phase order).

## Design decisions

- Pin before refactor (Plan phase 1): boundary and accumulation assertions are written against today's behavior so the ownership move cannot silently change them (REQ-004, REQ-002 via the seq 01/02 rows).

## Alternatives considered

N/A: the Plan fixed the three-part test class (Tests section).

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_splitter.py`

### Procedure
1. Add `TestDiscardOwnership` (new) with the boundary test: build a splitter via `_make_io_splitter(tmp_path)` (or `_make_splitter()` where no I/O is needed), call `_build_chunk_list` twice on discard-producing content, and assert the second call's totals reflect only its own discards (REQ-004). Run green against the current code (Plan phase 1).
2. Add the accumulation test: call `_chunk_code` twice on discard-producing blocks and assert the counters accumulate across the two calls — the documented contract (REQ-004). Run green against the current code.
3. After the seq 01/02 edits, add the ownership test: `ChunkEnglishMixin` has no `_discarded_count` or `_discarded_chars` attribute (`"..." not in ChunkEnglishMixin.__dict__`-style check), while `ChunkSplitter` declares both and owns `_record_discard` and `_reset_discard_counters` (REQ-004).
4. Run the two mutation checks with evidence recorded and restore (Plan Tests): removing the reset call from `_build_chunk_list` fails the boundary test; routing the heading path in `chunk_splitter.py` to a no-op hook fails `TestDiscardLogging` (REQ-006).

### Method

One new test class; `TestDiscardLogging` (`:1738`), `TestCodeChunkSizeBound` and the English and heading discard tests stay unmodified (REQ-002 via seq 01).

### Details

Phase 1 runs: tests 1 and 2 green before any production edit; the ownership test is written only after seq 01/02 land, keeping the whole suite green at every commit in the batch.

## Compatibility considerations

No production code changes in this row; existing discard tests pass unmodified throughout (REQ-002).

## Security considerations

N/A: tests only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green at every phase step (Plan phases 1-2).
- Both mutation results recorded with restore confirmed clean (REQ-006, AC-3).
- `uv run pytest tests/rag/ingestion -q` — green (Plan phase 4, shared).

## Completion criteria

AC-3: the boundary test fails under both stated mutations; the ownership test green after seq 01/02; all kept tests unmodified and green.

## Out of Scope

The production ownership move (seq 01, 02), the docs caveats (seq 04), and the discard rules themselves (UNCHANGED).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120142 | 20261219-120142 | TestDiscardOwnership added, boundary, accumulation, and ownership parts. Ownership test asserts mixin __dict__ empty, ChunkSplitter annotations hold the counters, hook resolvable as callable. Boundary and accumulation parts ran green against unchanged code before the move (phase 1 pin). |
| 2 | Add or update tests per Validation plan (this row is the test update) | Completed | 20261219-120142 | 20261219-120142 | 103 passed after seq 01 and seq 02 landed, kept tests unmodified. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120143 | 20261219-120143 | Mutation 1 evidence, removing the reset from _build_chunk_list fails the boundary test, assert 2 == 1. Mutation 2 evidence, routing the heading path to a no-op hook fails TestDiscardLogging T_002 and T_004. Restored from a /tmp backup copy, not git checkout, suite re-green 103 passed. |
| 4 | N/A: test-only row, no documentation change | N/A | — | — |  |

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
- **Requirement ID**: `REQ-004` (boundary, accumulation, ownership tests), `REQ-006` (mutation evidence)
- **Source issue**: issues/20261215-004509_chunkrev009_discard-counter-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190018_chunkrev009_discard-counter-ownership.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231027
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`
