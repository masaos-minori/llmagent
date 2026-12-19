## Goal

Remove the discard counter declarations and the stale justification comment from `ChunkEnglishMixin` in `scripts/rag/ingestion/chunk_english.py` and route its post-filter discard through the host-provided `_record_discard` hook (REQ-001), with reported numbers unchanged (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_english.py` — the class-head comment and counter declarations (`:25-30`), the post-filter increment sites (`:44-45`), and a host-provided hook declaration following the `_settings` pattern.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the counters are declared at `chunk_english.py:29-30` under a comment (`:25-28`) justifying class-level initialization for `object.__new__` splitters; `rg` finds `object.__new__` only in two test docstrings that say the opposite, and no test builds `ChunkEnglishMixin` bare — the justification is stale (Plan Background).
- The mixin's existing host contract pattern is the bare annotation `_settings: ChunkSettings` at `:21`; the hook declaration follows that pattern so mypy resolves `self._record_discard(...)` without the mixin owning storage (Plan Step 2 correction: "mypy requires the declaration of whatever the mixin calls").
- Landing order: this edit lands in the same batch as seq 01, which adds `_record_discard` to `ChunkSplitter`; the mixin host always composes with `ChunkSplitter` (`chunk_splitter.py:151`), so the hook exists at runtime. Cross-plan overlap: chunkrev003 (call sites) and chunkrev004 (docstring) edited other functions of this file earlier; chunkrev013 targets the module placement later. Sequencing dependency, not a conflict.

## Design decisions

- Delete-and-declare-hook rather than keep the declarations (Plan recommendation, UNK-01): the single storage lives in `ChunkSplitter` (seq 01); the mixin keeps only the contract annotation (REQ-001).

## Alternatives considered

N/A: recorded and rejected in the Plan (UNK-01 value object deferred).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_english.py`

### Procedure
1. Delete the stale comment block at `:25-28` and the two counter declarations at `:29-30` (REQ-001).
2. Declare the host-provided hook next to the `_settings` annotation (`:21`), following that pattern so mypy accepts the call (`_record_discard: Callable[[int, int], None]` or the equivalent the existing contract style supports) (REQ-001).
3. Replace the post-filter increments at `:44-45` (`self._discarded_count += 1`, `self._discarded_chars += len(stripped)`) with one call `self._record_discard(1, len(stripped))` (REQ-001); arithmetic identical (REQ-002).

### Method

Two declarations deleted, one hook annotation added, two statements replaced by one call; the `Callable` import added if the annotation needs it (ruff settles unused imports).

### Details

The English measurement basis (stopword-stripped length, `len(stripped)`) stays in this call site and is documented by seq 04; the discard tests around `_chunk_english` stay unmodified (REQ-002).

## Compatibility considerations

Reported numbers identical (REQ-002); `TestDiscardLogging` and the English discard tests pass unmodified (AC-2); the mixin is never composed outside `ChunkSplitter`, so removing its storage breaks no other host (Plan Background).

## Security considerations

N/A: internal attribute ownership change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green; the seq 03 ownership test (no counter attributes on `ChunkEnglishMixin`) passes after this edit (REQ-004 via seq 03).
- `uv run mypy scripts`, `uv run ruff check` — green (Plan phase 4).

## Completion criteria

AC-1: the file declares no counter attribute, no `object.__new__` comment remains, and the post-filter records through the hook; AC-2: discard numbers identical.

## Out of Scope

The reset boundary and counter storage (seq 01), the tests (seq 03), the docs caveats (seq 04), the Japanese discard vocabulary (UNK-02), and the English sentence loop wording (chunkrev004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120141 | 20261219-120141 | Stale comment and counter declarations deleted, Callable import plus hook attribute annotation added, post-filter increment replaced by the hook call. Line citations shifted about 3 lines, constructs verified, treated as shift-only. |
| 2 | Add or update tests per Validation plan (test row handled by seq 03) | Completed | 20261219-120141 | 20261219-120141 | Phase 1 tests green against unchanged code (shared with seq 01). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120142 | 20261219-120142 | Mypy mixin hook pattern probe green before the edit, ruff and module-size gates green. |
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
- **Requirement ID**: `REQ-001` (declarations removed, hook used), `REQ-002` (numbers unchanged)
- **Source issue**: issues/20261215-004509_chunkrev009_discard-counter-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190018_chunkrev009_discard-counter-ownership.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231027
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`
