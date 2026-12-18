## Goal

Add the four journal tests to `tests/rag/ingestion/test_file_routing.py` — recorded failing against the current code first — pinning the once-per-run read, the `begin_run` reset, the once-per-load damage warning, and the failed-append decision (REQ-005, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `ffeb61e10` plus the landed 121230 batch: superseded — the ingestrev009 batch `20261218-121230` (its seq 02) already landed and edited this file: its two sidecar tests sit in `TestRouteSidecar` and the builder test class landed as `TestBuildErrorMetadata`. Anchors re-measured: payload fixture `_write_chunk_payload` at `:45`; the builder test class at `:56`; `TestRouteSidecar` at `:101` running `router.route(...)` over the `registered`/`chunk`/`failed` layout under `tmp_path` — the fixture style the journal tests reuse. The file has no test that counts journal reads or covers a damaged journal line (plan Target Files row, re-confirmed).
- The journal file for this layout sits at the router's `rag-src` root (`tmp_path/journal.jsonl` in these fixtures); re-anchor the exact path against `FileRouter._journal_path()` at implementation time.
- The read-counting wrapper counts only journal-file reads: the loader path is `journal_path.read_bytes()` (`scripts/rag/ingestion/file_routing.py:261`, re-anchored); other reads in the flow (payload parsing) must not be counted (plan Tests wording "count reads of the journal file through a wrapper around `Path.read_bytes`").
- Recorded expectations against the current code (plan Phase 1): the single-read, reset and damage tests fail (no cache, no `begin_run`, no warning today); the failed-append test passes before and after — it guards the new cache against a wrong refresh policy.
- Cross-batch: the ingestrev009 batch `20261218-121230` (its seq 02) already landed, adding its two sidecar tests and the builder rename to this file; different tests, landed in the recorded order (plan Assumptions). `tests/rag/ingestion/test_ingestion_summary.py` stays unmodified (plan Reference Files row).

## Design decisions
- Four new tests (names from plan Tests, kept exact): `test_journal_is_read_once_per_run_and_appended_entry_is_honored` (new), `test_begin_run_rereads_an_edited_journal` (new), `test_damaged_journal_line_warns_once_and_routing_continues` (new), `test_failed_journal_append_does_not_mark_the_source_moved` (new); grouped in a new journal-cache test class next to `TestRouteSidecar` (class name at implementer discretion, file style `Test*`).
- (a): two `route()` calls on one `FileRouter` → the counting wrapper sees exactly one journal read, and the entry the first call appended (a `moved` source) is honored by the second call's skip (REQ-005 first clause; AC-1).
- (b): after a run, edit the journal file (append a `moved` line for another source that is still in `chunk/`), call `begin_run` (name created by seq 01; cited without re-declaring), route again — the edit is honored and the file re-read (REQ-005 second clause; AC-1).
- (c): journal holds one truncated line plus one valid `moved` entry whose source is being routed — assert exactly one WARNING record for the load naming the journal path and the unparsable count (caplog), the valid source is skipped, nothing raises (REQ-005 third clause; AC-3).
- (d): patch `Path.open` to raise `OSError` for the journal file only — the WARNING is logged, the append returns `False` (name-level contract owned by seq 01), and a following `route()` call does not skip the source: the journal never recorded it and the cache was not refreshed (REQ-005 fourth clause; AC-2).
- Mutation evidence (plan REQ-006, run after Phase 2 against `scripts/rag/ingestion/file_routing.py`): removing the `already_moved` skip must fail the existing `test_retry_of_journalled_move_is_idempotent`; never refreshing the cache after an append must fail (a); making `begin_run` a no-op must fail (b); each recorded, then reverted (AC-4).

## Alternatives considered
- Putting the tests in `test_ingestion_summary.py`: rejected — that file is pinned unmodified by this plan (kept-tests row), and the new cases target `FileRouter` internals (read counts), the `test_file_routing.py` scope.

## Implementation
### Target file
`tests/rag/ingestion/test_file_routing.py`

### Procedure
- Plan Phase 1: add the four tests and run them, recording that (a), (b) and (c) fail against the current code and (d) passes (the plan's recorded baseline).
- Plan Phase 2 (with seq 01/02): leave the tests unmodified; they turn green with the cache, `begin_run` and the damage warning.

### Method
- Run `uv run pytest tests/rag/ingestion/test_file_routing.py -q` at each phase; run the three mutation checks after Phase 2 and record results; suite delta +4 recorded against the 593-collected directory baseline (re-measured 20261218 after the landed 121230 batch; the generation-time baseline was 563).

### Details
- Patched failure injection must target only the journal file (by path name match), keeping moves and payload reads real.

## Compatibility considerations
- The existing journal, conflict and retry tests in `test_ingestion_summary.py` pass unmodified (AC-4).
- The 009 batch's sidecar-write-failure tests in this file are independent fixtures; no shared helper changes.

## Security considerations
N/A: test-only change (tmp_path fixtures).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_file_routing.py` | Phase 1 red baseline, Phase 2 green | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | (a)/(b)/(c) recorded red pre-change, all four green after (AC-1 to AC-3) |
| Mutation evidence | plan REQ-006 | apply each named mutation in `file_routing.py`, run, revert | Each witnessed failing; recorded (AC-4) |
| Kept tests | unmodified | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py -q` | Green (AC-4) |
| Gates | Static | `uv run ruff check` | Green |

## Completion criteria
- The four tests pin one read per run with appended entries honored, a `begin_run` re-read of an edited journal, exactly one damage warning per load with the skip intact, and no moved-mark on a failed append, with the three mutation results recorded (AC-1 to AC-4).

## Out of Scope
- The cache, `begin_run`, the append return value and the damage warning (seq 01); the `ingest_all` call (seq 02); the docs (seq 04/05); `test_ingestion_summary.py` (kept unmodified).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — |  |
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
- **Requirement ID**: `REQ-005` (the four journal tests); `REQ-006` (mutation evidence)
- **Source issue**: issues/20261214-215054_ingestrev010_moved-source-journal-growth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181003_ingestrev010_moved-source-journal-growth.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122025
- **Related target files**: `tests/rag/ingestion/test_file_routing.py`
