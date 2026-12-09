## Goal
Make `FileRouter.route()` return a structured per-file routing result, record every move attempt in
an append-only JSONL journal, and apply the documented destination-conflict rule.

## Scope
**Release unit**: routing recovery with its documentation

- Structured routing results including the post-commit pending state (REQ-003, AC-3).
- One journal entry per move attempt, the conflict rule, and `shutil.move` kept as the mechanism.

## Assumptions
- `route()` (`scripts/rag/ingestion/file_routing.py:45-101`) changes from `-> None` to a list of
  `RoutingResult` (new) entries, one per attempted file.
- `RoutingResult` (new) carries `source`, `destination`, `status` (`moved`, `failed`,
  `skipped_conflict` (new), `db_committed_routing_pending` (new)) and `failure_reason`; status
  `db_committed_routing_pending` (new) is set when the DB commit succeeded before the move failed, which is
  the only place a routing failure can occur (Plan Architecture).
- The journal path is `journal.jsonl` (new) under `rag-src/`, derived from `self._chunk_dir.parent`
  exactly as `failed_dir` is (`:50`), so `FileRouter.__init__` (`:40-43`) and its call site
  (`scripts/rag/ingestion/ingester.py:135`) need no new argument and no new configuration key
  (`config/ingester.toml`, reference row).
- Idempotent retry: an attempt already recorded as `moved` is never re-attempted, so a retried run
  reads the journal before moving; the DB commit path is unchanged (`rules` boundary: no schema change,
  Plan D3).
- The conflict rule is the documented one the tests pin: an existing destination name is kept, the
  attempt is recorded as `skipped_conflict` (new), and the incoming file stays where it is (D4).
- Step 3a verification finding (20261209): the status vocabulary has no member for a retry skip, so the
  owner decision reuses the existing `moved` — a file already recorded as `moved` is reported as `moved`
  with no new journal line. Row 3 pins it as no move, no new journal line, and no re-inserted DB row.

## Design decisions
- The journal and the conflict rule live in `file_routing.py` because it is the only module that
  performs moves (Plan Architecture).
- Journal writes go through one helper, `append_journal_entry` (new), so `FileRouter.route` stays at or
  below radon grade C (`B(10)` today, Plan risk mitigation).
- Step 4 complexity finding (20261209): `FileRouter.route` rose from `B(10)` to `C(14)` with the conflict
  rule and the journal helper, which is still at or below grade C, so the Plan complexity gate holds.
- `orjson` is used for the journal entry, matching the existing sidecar write (`:83`).

## Alternatives considered
- A DB table for routing state — rejected by the owner decision and by the DB-schema scope boundary (D3).
- Overwriting an existing destination with the new artifact — rejected by D4: it would destroy the
  evidence of the first run.

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`
### Procedure
- Add `RoutingResult` (new) and `append_journal_entry` (new); `route()` builds one result per
  attempted file and returns the list.
- In the successful-move branch (`:53-76`): before `shutil.move`, check whether the destination
  exists; if it does, record `skipped_conflict` (new) and leave the file in place. On `OSError` (`:59`),
  record `db_committed_routing_pending` (new) instead of only logging, keeping the existing log call
  unchanged.
- In the failed-file branch (`:78-106`): keep the sidecar write and the unknown-reason WARNING, and
  record each attempt's status (`moved`, `failed`, `skipped_conflict` (new)) with `failure_reason`.
- Write one journal line per attempt through `append_journal_entry` (new) with `run_id`, `timestamp`,
  `source`, `destination`, `status`, `failure_reason`. `run_id` is the process id plus run start time.
- Before moving, skip a file whose journal entry is already `moved`; that is what makes the retry
  idempotent.
### Method
- The existing `import shutil` sites (`:56`, `:96`) remain inside the branches — the implementation-shape
  pin (`tests/integration/test_ingestion_e2e.py:135-143`) asserts `shutil.move` stays in `route()`.
- Branch count: one conflict test plus one helper call per branch; re-run `radon cc` after the change.
### Details
- The journal is append-only; no entry is rewritten, so a failed attempt followed by a successful retry
  leaves two entries for the same name.
- Consumers: ops tooling reading `failed/` and the new `journal.jsonl` (Plan Affected areas).

## Compatibility considerations
- `route()`'s return contract changes from `None` to a list; the pins that read it are target rows in
  the same release unit (rows 3, 4, 5).
- `file_routing.py` is not in the pyproject coverage `omit` list, so diff-cover applies to its changed
  lines. `rag-src/` is not part of the deploy sync, so `journal.jsonl` (new) is created on the first
  production run in the existing `/opt/llm/rag-src/` directory; `ls -la /opt/llm/rag-src` shows `chunk/`
  and `registered/` only, no journal and no `failed/` directory today.

## Security considerations
N/A: the journal records file paths and reasons already observable in the log; no new input is parsed.

## Rollback considerations
Revert the commit. The journal is an appended artifact; removing the code leaves the file unread, and
no persisted schema depends on it.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_ingestion_summary.py` (move-failure injection, conflict rule,
  retry idempotency)
- `uv run pytest tests/rag/ingestion/test_ingester.py` (sidecar and mixed-routing pins)
- `uv run radon cc -s scripts/rag/ingestion/file_routing.py`
- `uv run ruff format scripts/rag/ingestion/file_routing.py`; `uv run ruff check scripts/rag/ingestion/file_routing.py`; `uv run mypy scripts/rag/ingestion/file_routing.py`

## Completion criteria
- A move failure is visible in the run result as `db_committed_routing_pending` (new) plus a journal entry (AC-3).
- A retried run completes routing without duplicate DB rows, and a destination conflict keeps the
  existing name and records `skipped_conflict` (new) (AC-3).
- `FileRouter.route` stays at or below radon grade C (Plan complexity gate).

## Out of Scope
- Reading the routing counters into the run summary and deriving the exit code (row 1's document).
- The documentation of the journal and the recovery procedure (row 8's document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `RoutingResult` (new), `append_journal_entry` (new), the conflict rule, and the structured return in `route()` | Completed | 20261209-144014 | 20261209-144014 | plan step 1; RoutingStatus and RoutingResult, append_journal_entry, _journal_path from chunk_dir.parent, conflict rule, retry skip reporting the recorded moved status with no new journal line, journal failures logged not raised |
| 2 | Tests: covered by the row 3 document (`tests/rag/ingestion/test_ingestion_summary.py`) | Completed | 20261209-144014 | 20261209-144014 | plan step 3; pinned by tests/rag/ingestion/test_ingestion_summary.py (13 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests, including `radon cc` | Completed | 20261209-144014 | 20261209-144014 | plan step 4; targeted run tests/rag/ingestion/ 473 passed; gates pass; radon: FileRouter.route rose B(10) to C(14), at or below grade C; end-of-batch full suite 18623 passed 4 skipped, diff-cover 93% with lines 90-91 (journal write failure logged) and 250-251 (malformed journal line skipped) uncovered, above the 90 gate |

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
- **Requirement ID**: REQ-003 (structured routing results, journal, idempotent retry, conflict rule)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `scripts/rag/ingestion/file_routing.py`
