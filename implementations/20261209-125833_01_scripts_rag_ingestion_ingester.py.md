## Goal
Make `RagIngester.ingest_all()` return a structured run summary that counts every group and
routing outcome, and make the CLI entry point derive the process exit code from that summary.

## Scope
**Release unit**: summary and exit code with the routing result

- Add the run-summary dataclass and its counters for grouping rejections and routing failures
  (REQ-001, AC-1).
- Derive the `0`/`1` exit code in `main()` from the summary and apply `sys.exit(main())`
  (REQ-002, AC-2).

## Assumptions
- `IngestionRunSummary` (new) carries counters plus the consistency report, so `main()` can
  derive the exit code from one object (Plan Assumptions).
- `IngestUrlResult` keeps its current fields and pins; the summary is a run-level object, not a
  per-URL result (Plan D1).
- Routing counters come from the structured result returned by `FileRouter.route()` in row 2's
  document; this document consumes it, it does not define its shape.
- A run that processes nothing (capacity refusal at `scripts/rag/ingestion/ingester.py:188-189`,
  empty `chunk/` at `:191-193`) returns a zero-counter summary instead of `None`. Its exit code is not
  pinned by the Plan: `D2` reads the verification state, and a nothing-run performs no verification, so
  `main()` would return `1`. Needs confirmation (non-blocking, recorded here): confirm whether a
  nothing-run exits `0` or `1` before the exit-code tests in row 3 are written. The return-shape pins in
  rows 5, 6 and 10 read the summary counters, not the exit code, so they are unaffected either way.
- Compatible with the generation-lifecycle plan's row for the same file: generation-scoped naming
  and pointer activation there, summary and exit code here (Plan Assumptions, additive).

## Design decisions
- A new dataclass `IngestionRunSummary` (new) in `scripts/rag/ingestion/ingester.py`; `ingest_all()`
  returns it instead of `RagConsistencyReport | None` (D1).
- Grouping rejections are recorded as one entry per rejected file with the original
  `IngestionFailureReason`, so the cause survives rather than collapsing into a count (D1).
- `main()` returns `int`; the exit-code rule is `0` only when every group succeeded, the
  verification state is verified, and no move failed — `1` otherwise (D2, owner decision).

## Alternatives considered
- Keep returning `RagConsistencyReport | None` and derive counts in `main()` — rejected by D1:
  `main()` cannot see grouping rejections that never produced a result (`:194-195`).
- Extend `IngestUrlResult` with routing fields — rejected: its pins observe per-URL results.
- A third exit value for a confirmed inconsistency — rejected by the owner decision; the repository
  convention has two values (`scripts/rag/ingestion/chunk_splitter.py:677`).

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`
### Procedure
- Add `IngestionRunSummary` (new) with the counters named by REQ-001: successful and failed groups,
  chunks, embedding failures, rolled-back chunks, routing failures, plus the consistency report.
- At `:194-195`, keep `self._chunk_grouping_strategy.group(chunk_files)` and record each rejected
  file as one summary entry with its reason before `self._route_group_failed(rejected_files)`.
- Count the routing outcomes at the `self._file_router.route(...)` call sites (`:343`, `:391`,
  `:465`, `:472`) into the summary; the call sites keep their arguments unchanged.
- Keep the existing aggregation (`:215-221`) and the `=== done:` log line (`:222-230`), and extend
  it with the rejected-group and routing-failure counts.
- Return the summary instead of `consistency_report` (`:239`).
- Change `main()` (`:501`) to return `int` derived from the summary, and make the entry point
  `sys.exit(main())` (`:522-524`).
### Method
- Counting stays inside `ingest_all()` through a small helper so the function remains at radon grade
  C; `RagIngester.ingest_url_group` is not modified (Plan risk mitigation).
- Exit-code derivation reads the verification state only through `DocumentManager.check_consistency`
  (`scripts/rag/ingestion/document_manager.py:130-139`): `None` means unavailable and exits `1`.
### Details
- The commit boundary (`scripts/rag/ingestion/transaction_commit.py`) is unchanged; routing failures
  occur strictly after a successful commit, which is what makes the post-commit state meaningful.
- `RagIngester.ingest_all` is also read by the MCP ingestion path; consumers that do not inspect the
  return value are unaffected (`:180`).

## Compatibility considerations
- `ingest_all()`'s return type changes; the pins that read it are target rows in the same release
  unit (rows 3, 5, 6, 10). Reference-file pins that observe side effects only must stay green.
- `scripts/rag/ingestion/ingester.py` is in the pyproject coverage `omit` list, so it is verified
  through its integration tests (Plan Validation plan).

## Security considerations
N/A: no trust boundary or input handling changes; the exit code is a process contract.

## Rollback considerations
Revert the commit; the summary is additive and no persisted state is written by this row.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_ingester.py`
- `uv run pytest tests/rag/ingestion/` (non-target consumers, regression)
- `uv run radon cc -s scripts/rag/ingestion/ingester.py scripts/rag/ingestion/file_routing.py`
- `uv run ruff format scripts/rag/ingestion/ingester.py`; `uv run ruff check scripts/rag/ingestion/ingester.py`; `uv run mypy scripts/rag/ingestion/ingester.py`

## Completion criteria
- `ingest_all()` returns `IngestionRunSummary` (new) and its counters equal the committed rows and the
  routed files, with the original failure cause preserved per rejected file (AC-1).
- `main()` returns `int` and `sys.exit(main())` is used; full success exits `0`, any recorded failure
  exits `1` (AC-2).
- `ingest_all` stays at or below radon grade C and the changed-path gates pass (AC-4).

## Out of Scope
- The structured routing result, the journal, and the conflict rule (row 2's document).
- The artifact envelope, generations, and the active-generation pointer (issue
  `20261125-093151_ragrem006_rag-artifact-generations.md`).
- Documentation of the exit codes (rows 7 and 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `IngestionRunSummary` (new), the counters, and the summary return in `ingest_all()` | Pending | — | — | plan step 1 |
| 2 | Change `main()` to return `int` and use `sys.exit(main())` | Pending | — | — | plan step 2 |
| 3 | Tests: covered by the row 3 document (`tests/rag/ingestion/test_ingestion_summary.py`) | Pending | — | — | plan step 3 |
| 4 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests, including `radon cc` | Pending | — | — | plan step 4 |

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
- **Requirement ID**: REQ-001 (structured run summary from `ingest_all()`), REQ-002 (exit-code rule)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `scripts/rag/ingestion/ingester.py`
