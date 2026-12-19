## Goal

Move the per-file discard accumulator to `ChunkSplitter` in `scripts/rag/ingestion/chunk_splitter.py`: the counters are declared here, `_record_discard` (new) and `_reset_discard_counters` (new) are owned here, and the reset boundary is explicit (REQ-001, REQ-003), with the heading and code writer sites routing through the hook and every reported number unchanged (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — counter declarations, `_record_discard` (new), `_reset_discard_counters` (new), the heading (`:407-408`) and code (`:435-436`) writer sites, the reset in `_build_chunk_list` (`:475-476`), and the counters' comments and method docstrings.
- Companion files (own procedures in this Plan): `scripts/rag/ingestion/chunk_english.py` (seq 02), `tests/rag/ingestion/test_chunk_splitter.py` (seq 03).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the counters are class attributes of `ChunkEnglishMixin` (`chunk_english.py:29-30`), reset in `_build_chunk_list` (`chunk_splitter.py:475-476`), read in `process_file` (`:306-319`), and incremented at four sites (English post-filter `chunk_english.py:44-45`, heading `chunk_splitter.py:407-408`, code `chunk_splitter.py:435-436` via `_approx_discarded_block_count`); `ChunkSplitter(ChunkEnglishMixin, ChunkJapaneseMixin)` at `:151` is the only production composition, and `ChunkJapaneseMixin` does not touch the counters.
- The stale `object.__new__` justification comment (`chunk_english.py:25-28`) is confirmed stale: no test builds the mixin bare (seq 02 removes the comment).
- Reset-boundary contract per the Plan Background: a directly called chunker (for example `TestCodeChunkSizeBound` calling `_chunk_code`) accumulates across calls; totals are valid only between `_build_chunk_list` and the `process_file` report. The Plan documents that boundary instead of pretending per-call independence (REQ-003).
- `check_evidence_freshness.py` flagged only `docs/21_rag/rag_05_03-logging.md` (the seq 04 target, re-verified: line 45 documents `discarded_count` and `discarded_chars` without the caveats). No Plan correction needed.
- Cross-plan overlap: chunkrev013 (module split) starts from this ownership (Plan Scope); chunkrev004 touched `chunk_english.py` earlier for docstrings only. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 9. Sequencing dependency, not a conflict.
- UNK-01 recommendation taken: instance state with one hook and one reset boundary; the per-file value object is a later step. UNK-02 (Japanese discard vocabulary) untouched.

## Design decisions

- Host-owned state with a recording hook (Plan UNK-01): the mixin calls `self._record_discard(...)` and declares it as host-provided the way it already declares `_settings: ChunkSettings` (`chunk_english.py:21`), so mypy sees the contract without the mixin owning storage (REQ-001).
- Numbers unchanged: `_record_discard(count, chars)` adds to the same two totals the direct `+=` writes updated; the approximation of `_approx_discarded_block_count` (exact chars, approximate count) is preserved as is (REQ-002, Plan Out-of-Scope).

## Alternatives considered

N/A: the per-file value object is recorded in the Plan (UNK-01) and deferred; it touches every site and is out of scope here.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Before editing the code, land the seq 03 pinning tests (TestDiscardOwnership boundary and accumulation parts) green against the current code (Plan phase 1).
2. Declare `_discarded_count` and `_discarded_chars` on `ChunkSplitter` (initialized in `__init__`) with a comment naming the validity window: totals are reset by `_reset_discard_counters` (new) inside `_build_chunk_list` and reported by `process_file`; a chunker called directly accumulates (REQ-001, REQ-003).
3. Add `_record_discard(self, count: int, chars: int) -> None` and `_reset_discard_counters(self) -> None` methods; their docstrings state the boundary (REQ-003).
4. Route the four writer sites through the hook: the heading path (`:407-408`) calls `self._record_discard(1, len(section))`; the code path (`:435-436`) calls `self._record_discard(self._approx_discarded_block_count(blocks, chunks), diff)`; `_build_chunk_list` (`:475-476`) calls `self._reset_discard_counters()` as its only reset caller (REQ-001).
5. Remove nothing from `process_file`'s read sites (`:306-319`) beyond what type resolution needs; reported levels and record fields are unchanged (REQ-002).

### Method

State move plus a two-argument hook; identical arithmetic, identical reported values (REQ-002); module size impact is small against the 3060 B headroom (Plan Design).

### Details

`ChunkJapaneseMixin` stays untouched (Plan Background). The hook signature is the smallest contract that covers both bases: the English post-filter passes `len(stripped)` (seq 02), the heading path `len(section)` — the two measurement bases stay distinct and are documented by seq 04.

## Compatibility considerations

`TestDiscardLogging`, the English, heading and code discard tests pass unmodified (REQ-002, AC-2); the mixin host contract extension (`_record_discard` (new)) is internal to the `ChunkSplitter` composition — no external caller of the mixins exists (Plan Design).

## Security considerations

N/A: internal state ownership change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green; after the seq 02 edit, the ownership test also passes (Plan phases 1-2).
- Two mutation checks with evidence recorded and restore (shared with seq 03): dropping the reset from `_build_chunk_list` fails the boundary test; routing the heading path to a no-op hook fails `TestDiscardLogging` (REQ-006, AC-3).
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (Plan phase 4).

## Completion criteria

- AC-1: `ChunkSplitter` declares both counters and both methods; the four writer sites and the reset route through them.
- AC-2: `TestDiscardLogging` and the discard tests pass unmodified with identical numbers.
- AC-3: the boundary test fails under both mutations.

## Out of Scope

The per-file value object (UNK-01 deferred), making the code path's item count exact, the Japanese discard vocabulary (UNK-02), the formatter `extra=` limitation, and the mixin module placement (chunkrev013).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120140 | 20261219-120140 | Implemented per plan UNK-01 route. Counters as class-level annotations initialized in __init__ (needed by the ownership test annotation check), hook as method override of the mixin attribute annotation (mypy probe green), heading and code writer paths routed through the hook, reset called from _build_chunk_list. Line citations shifted about 3 lines after earlier batch edits, constructs verified, treated as shift-only. |
| 2 | Add or update tests per Validation plan (seq 03 test row) | Completed | 20261219-120140 | 20261219-120140 | Phase 1 pinning tests green against unchanged code, see seq 03. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120141 | 20261219-120141 | Mutation evidence recorded in seq 03 per shared REQ-006. mypy and ruff green, module-size gate green, targeted suite 103 passed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by seq 04 |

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
- **Requirement ID**: `REQ-001` (splitter owns counters, hook, reset), `REQ-002` (numbers unchanged), `REQ-003` (explicit reset boundary); shared mutation evidence under `REQ-006`
- **Source issue**: issues/20261215-004509_chunkrev009_discard-counter-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190018_chunkrev009_discard-counter-ownership.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231027
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/chunk_english.py`, `tests/rag/ingestion/test_chunk_splitter.py`
