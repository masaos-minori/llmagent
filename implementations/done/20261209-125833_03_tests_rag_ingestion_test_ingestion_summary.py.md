## Goal
Create the failure-injection, exit-code, and retry-idempotency tests for the run summary and the
routing journal.

## Scope
**Release unit**: summary and exit code with the routing result

- New test module for REQ-005: move failure, rejected-group counting, the three verification states,
  exit-code derivation, and retry idempotency (AC-1, AC-2, AC-3).

## Assumptions
- The target file does not exist yet; it is created by this procedure (row 3, `New file`).
- The tests read `IngestionRunSummary` (new) as row 1 defines it and `RoutingResult` (new) as row 2
  defines it; this document does not change either shape.
- Fixture conventions follow the neighbouring ingestion tests: in-memory SQLite, mocked `httpx`,
  `tmp_path`, and a config dict with `rag_src_dir` (see `tests/rag/ingestion/test_ingester.py:16-33`).
- The journal path in tests is `tmp_path / "journal.jsonl"` (new), matching the derivation from
  `self._chunk_dir.parent` in `scripts/rag/ingestion/file_routing.py:50`.

## Design decisions
- One test per acceptance item, so AC-1, AC-2 and AC-3 each have a named pin (Plan Tests).
- Failure is injected by patching `shutil.move` (the mechanism the implementation-shape pin protects),
  not by changing production code paths.

## Alternatives considered
- Extending `tests/rag/ingestion/test_ingester.py` with these cases — rejected: the Plan records this
  as its own row, and the summary tests need a different fixture (a run, not one group).

## Implementation
### Target file
`tests/rag/ingestion/test_ingestion_summary.py` (new)
### Procedure
- `test_move_failure_marks_pending_and_writes_journal` (new): inject an `OSError` from `shutil.move`,
  assert the result status is `db_committed_routing_pending` (new) and that one journal line exists
  with `run_id`, `timestamp`, `source`, `destination`, `status`, `failure_reason`.
- `test_rejected_group_counted_with_original_cause` (new): a group rejected during grouping is counted
  as failed with its original `IngestionFailureReason`, one entry per rejected file.
- `test_verification_states_map_to_exit_codes` (new): verified clean report → `0`; unavailable
  (`check_consistency()` returns `None`) → `1`; findings-based inconsistency → `1`. No timeout state
  (Plan D5).
- `test_retry_of_journalled_move_is_idempotent` (new): a move already recorded as `moved` is not
  re-attempted and no DB row is re-inserted; the skipped file is reported with the existing `moved`
  status and the journal gains no new line (owner decision, see row 2).
- `test_destination_conflict_keeps_existing_name` (new): the existing file is kept and the attempt is
  recorded as `skipped_conflict` (new).
- `test_exit_code_from_full_success` (new): every group succeeded, verification verified, no move
  failed → `main()` returns `0`; any recorded failure → `1` (AC-2).
- `test_exit_code_for_nothing_run` (new): a nothing-run — capacity refusal or an empty `chunk/` — reports
  zero counters with the verification state unavailable, so `main()` returns `1` (owner decision that
  resolved row 1's Needs confirmation).
- `test_rolled_back_chunks_counter` (new): a commit that raises `sqlite3.IntegrityError` counts the group's
  prepared chunks as rolled back, read from the commit failure branch per row 1's Method (Step 3a finding:
  this counter had no test here before).
### Method
- Use `main()` through its return value (`int`) rather than invoking the process, so the exit-code rule
  is asserted without spawning a subprocess.
- Assert counts against the DB rows written by the commit path, so AC-1 compares summary counters with
  committed rows and routed files.
### Details
- `run_id` is asserted only as present (process id plus run start time), not as a fixed value, so the
  test is deterministic.

## Compatibility considerations
- New module only; no existing pin changes. Impact-based regression for the non-target consumers is
  covered by the whole `tests/rag/ingestion/` run.

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit (the file is created by this procedure).

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingestion_summary.py`
- `uv run pytest tests/rag/ingestion/` (regression)
- `uv run ruff format tests/rag/ingestion/test_ingestion_summary.py`; `uv run ruff check tests/rag/ingestion/test_ingestion_summary.py`; `uv run mypy tests/rag/ingestion/test_ingestion_summary.py`
- Whole suite and changed-path gates per `rules/toolchain.md`, including diff-cover ≥ 90% on changed lines.

## Completion criteria
- Each acceptance item (AC-1, AC-2, AC-3) has a passing test in this module (AC-4).
- Failure injection and retry idempotency are pinned, and the changed-path gates pass.

## Out of Scope
- Updating the existing pins in rows 4, 5, 6 and 10.
- The documentation rows (7, 8, 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module and the failure-injection, exit-code, and retry-idempotency tests | Completed | 20261209-144014 | 20261209-144014 | plan step 3; 13 cases covering move failure and journal, conflict rule, retry idempotency, journal and sidecar reason parity, rejected-group counting, rolled-back counter, three verification states, exit codes, nothing-run, full success |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261209-144014 | 20261209-144014 | plan step 4; 13 passed; gates pass (ruff, mypy, test taxonomy, validation gates); end-of-batch full suite 18623 passed 4 skipped, diff-cover 93% |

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
- **Requirement ID**: REQ-005 (failure-injection, exit-code, and retry-idempotency tests)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `tests/rag/ingestion/test_ingestion_summary.py`
