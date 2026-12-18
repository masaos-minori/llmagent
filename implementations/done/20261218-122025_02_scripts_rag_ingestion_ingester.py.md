## Goal

Make `scripts/rag/ingestion/ingester.py` mark the run boundary for the routing journal cache: `RagIngester.ingest_all` calls `self._file_router.begin_run()` where it already resets its per-run routing counters (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `ffeb61e10`: superseded — the file is no longer unchanged since the evidence revision `632771286` (the ingestrev001 `c16f60dca`, ingestrev004 `e7bbc494e`, ingestrev005 `a1eb72837` and ingestrev007 `6436b43ee` batches edited it); anchors re-measured: `FileRouter` is built once per instance in `RagIngester.__init__` (`self._file_router = FileRouter(` at `:193`); `ingest_all` starts at `:237` and its per-run resets `self._routing_results = []` at `:263` and `self._rolled_back_chunks = 0` at `:264` sit before the capacity guard at `:265`; the four `self._file_router.route(...)` call sites are at `:423`, `:473`, `:544`, `:552`. File is 28077 B.
- `begin_run` is created by seq 01 (`scripts/rag/ingestion/file_routing.py`); this row only calls it. Landing order (plan Dependencies): satisfied — the ingestrev009 batch `20261218-121230` landed before this procedure; the four route call sites are not touched here.
- Cross-batch on this file: the ingestrev001, ingestrev003 (seq 01 of the batch `20261218-104852` area) and ingestrev005 batches edit other statements of `ingest_all` and its docstrings (plan Assumptions): this row adds one call next to the existing resets; compatible in any landing order. Re-anchor by statement text.

## Design decisions
- One added statement `self._file_router.begin_run()` next to the two existing reset statements at `:263-264` (re-anchored; before the capacity guard), because the resets are the file's existing per-run boundary and the journal cache must reset with them (REQ-001; plan UNK-04 taken).
- No new counter, no summary field, no docstring restructure beyond stating the reset where the behavior needs naming: the run-boundary statement is code-visible and the journal prose lives in the docs rows (seq 04/05).

## Alternatives considered
- Resetting inside `FileRouter.route()` on a time window or first-call-per-process heuristic: rejected — `FileRouter` outlives a run (once per `RagIngester`), so only the ingestion entry point can define the run boundary (plan Background correction).
- Leaving direct `ingest_url_group` callers without a reset: accepted and documented (plan UNK-04): they keep one lazy load per router, which is what seq 03's counting test pins.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Add the `begin_run` call at the `:263-264` reset site (re-anchored); touch no other statement in the file.

### Method
- Plan Phase 2, together with seq 01 and seq 03; run `uv run pytest tests/rag/ingestion -q` after.

### Details
- If the whole batch is refused by the capacity guard immediately after, the reset call has already run — a refused run leaves a fresh cache state, which is harmless (the next run reloads).

## Compatibility considerations
- `_record_routing`, `_build_summary` and `exit_code()` are untouched (AC-4 decisions unchanged).
- Tests that call `ingest_url_group` directly are unaffected: they get one lazy journal load per router (plan UNK-04).

## Security considerations
N/A: one method call; no new I/O.

## Rollback considerations
N/A: revert the commit (seq 01 reverts with it — the call depends on the new method).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | run-level journal tests through `ingest_all` (seq 03) | `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` | Green; `begin_run` honored at the run boundary (AC-1) |
| Existing run behavior | unmodified summary tests | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Green (AC-4) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check` | Green (AC-6) |

## Completion criteria
- Every `ingest_all` run drops the journal cache at its per-run reset site, so the first `route()` of the run re-reads the journal (REQ-001, AC-1).

## Out of Scope
- The cache and `begin_run` themselves (seq 01); the tests (seq 03); the docs (seq 04/05); `ingest_url_group`'s call sites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: test owner is seq 03 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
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
- **Requirement ID**: `REQ-001` (run-boundary call from `ingest_all`)
- **Source issue**: issues/20261214-215054_ingestrev010_moved-source-journal-growth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181003_ingestrev010_moved-source-journal-growth.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122025
- **Related target files**: `scripts/rag/ingestion/ingester.py`
