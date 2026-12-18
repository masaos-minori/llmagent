## Goal

Make `RagIngester` own the single run-scoped `ChunkReadCache`: build it, inject it into the three collaborators, read through it in `ingest_url_group`, clear it per run, delete the `_read_chunk_json` alias, and state the contiguity owner in two docstrings (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: `ingester.py` is unchanged since the evidence revision `632771286`; construction sites at `:181-185` (`EmbeddingService`, `ChunkGroupingStrategy()`, `FileRouter(...)`), the two group-check reads at `:331` and `:342`, the alias at `:468-470`, and `ingest_all` at `:224` all match the plan's cited inventory.
- Overlap judgment: `ingestrev008`/`009`/`010`/`012` declare `after` this Plan; `ingestrev004` edits `:347`-adjacent predicate statements at different lines (compatible). File is 26691 B today (gate 32768 B).

## Design decisions
- The cache is created in `RagIngester.__init__` before the three constructions (`:181`) — the collaborators are built once at construction time (plan Design, ownership bullet) — and passed as the `read_chunk` (new) argument to all three; `RagIngester` keeps it as `self._chunk_read_cache`.
- `ingest_all` clears the cache at the start and in a `finally` that wraps its body, so a raised run clears the memo too (REQ-003 "including on error"); the grouping call site, group check, and everything downstream then share one memo per run.
- `ingest_url_group` keeps both group-consistency/contiguity checks (UNK-02 decision): only the read source changes.

## Alternatives considered
- Build a fresh cache inside `ingest_all` and pass it per call: rejected — the collaborators hold the reader from construction time, so per-run ownership is expressed by clearing, matching the frozen Design.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- In `__init__`: create `self._chunk_read_cache = ChunkReadCache()` before `:181` and pass `read_chunk=self._chunk_read_cache` to `EmbeddingService` (`:181-183`), `ChunkGroupingStrategy` (`:184`), and `FileRouter` (`:185`); import `ChunkReadCache` from `rag.ingestion.pipeline_utils`.
- In `ingest_url_group`: replace `self._read_chunk_json(chunk_files[0])` (`:331`) and `self._read_chunk_json(cp)` (`:342`) with `self._chunk_read_cache(...)`.
- Delete `_read_chunk_json` (`:468-470`) entirely.
- In `ingest_all` (`:224`): clear the cache at the start; wrap the run body in `try`/`finally` that clears it again at the end.
- Add the `REQ-004` contiguity-owner sentences: one to `ingest_url_group`'s docstring (ingestion-side owner; `validate_generation` is the writer-side check; grouping alone is not enough because the method is callable with groups built by other callers), matching the twin sentence added to `ChunkGroupingStrategy.group` (seq 02).

### Method
- CC of `ingest_url_group` stays `D (21)` — the edit swaps call expressions without adding branches (plan risk row).
- The `_route_group_failed` paths, counters, `IngestUrlResult` shapes, and WARNING texts stay byte-identical (REQ-005).

### Details
- The alias deletion makes `rag.ingestion.pipeline_utils.read_chunk_json` no longer imported solely for the wrapper; keep the import only where still used in this module (ruff F401 gate), and confirm no other `_read_chunk_json` reference remains (`rg`).

## Compatibility considerations
- External callers of `ingest_url_group` (tests in `test_rag_ingester.py`, `test_rag_ingestion_pipeline.py`) keep the same signature and return values.
- `test_rag_ingester.py:649` is the only code caller of the deleted alias (re-pointed in seq 07); `test_ingester.py:5` mentions the name only in a docstring (no change).

## Security considerations
N/A: no new input surface; the cache holds in-memory validated documents for one run only.

## Rollback considerations
N/A: revert the commit; with seq 01-04 defaults present, behavior without the cache argument is identical to today.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | ingestion suite + counting tests (seq 06) | `uv run pytest tests/rag/ingestion -q` | 563 tests green (with the new file's tests added) |
| Complexity/size gates | Static | `uv run radon cc scripts/rag/ingestion/ingester.py -s -n B`; `uv run python tools/check_module_size.py`; `uv run lint-imports` | `ingest_url_group` stays `D (21)`; module under gate; import contracts green |

## Completion criteria
- One `ingest_all` run parses each chunk file at most once across grouping, group check, embedding, and sidecar writes; `_read_chunk_json` no longer exists; counters, rejections, and `exit_code()` are unchanged (AC-1, AC-3, AC-4, AC-5).

## Out of Scope
- Cache internals (seq 01); the dead capacity guard (ingestrev006); error-metadata observability (ingestrev009); module merging (ingestrev012).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-132032 | 20261218-132318 | Files: scripts/rag/ingestion/ingester.py |
| 2 | Verify ingestion suite stays green (with seq 06/07 tests) | Completed | 20261218-132318 | 20261218-134651 | 564 passed, 1 expected red: test_a_read_is_not_refused_at_critical (the alias caller re-pointed in seq 07); radon stays D (21), module 27493 B; baseline is 565 tests, not 563 (ingestrev012 added two) alias deletion landed; seq 07 re-point landed; full suite 20044 passed, known-failures baseline clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-132318 | 20261218-134631 | gates + mypy scripts green; row 3 closes with the end-of-batch full run |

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
- **Requirement ID**: `REQ-003` (cache ownership, alias deletion, per-run clearing); `REQ-004` (contiguity owner docstrings); `REQ-005` (behavior unchanged)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `scripts/rag/ingestion/ingester.py`
