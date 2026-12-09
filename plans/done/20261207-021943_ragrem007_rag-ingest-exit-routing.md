## Goal
Make an ingestion run report a structured summary, return a process exit code that schedulers can trust, and record post-commit file routing in a journal so a failed move is visible in the run result and retryable without duplicate DB rows.

## Priority
High

## Scope
- **In-Scope**: a structured run summary from `ingest_all()` (successful and failed groups and chunks, embedding failures, rolled-back chunks, routing failures); `main()` returning an int with `sys.exit(main())` and the 0/1 exit-code rule; structured routing results including `db_committed_routing_pending`, an append-only JSONL routing journal, idempotent retry, and the destination-conflict rule; failure-injection and retry tests; documentation of the ingestion exit codes and the routing recovery procedure.
- **Out-of-Scope**: the artifact envelope, generations, and the active-generation pointer (issue `20261125-093151_ragrem006_rag-artifact-generations.md`, this Plan's upstream dependency); the consistency-probe outcome vocabulary itself (issue `20261125-093148_ragrem003_rag-consistency-structured-probes.md`, read as a reference); DB schema changes; a consistency-check timeout mechanism (owner decision this cycle: the existing unavailable state is the only verification-failure state); `scripts/rag/ingestion/document_manager.py` pre-existing unused-variable findings (vulture, not part of this scope); production scheduler changes (read-only check only).
- **Dependencies**: this Plan cannot compute routing-failure counts or consume the structured consistency state until the generation-lifecycle plan lands, so its rows on the shared modules must be implemented after that plan's rows.
  - **Depends on**: issues/20261125-093151_ragrem006_rag-artifact-generations.md | phase all | the summary counts group by generation and the routing journal records generation-scoped file names; the shared modules are retargeted by that plan first
  - **Depends on**: issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md | phase all | the exit-code rule reads the structured verification state (`verified` / `inconsistent` / `unavailable`), which that plan defines

## Background
Verified against the evidence revision `e1f441e4220edb2f322db9dc63819d84c816e23e`:

- Confirmed: `main()` returns `None` and calls `ingester.ingest_all(args.force)` without using the result (`scripts/rag/ingestion/ingester.py:501-524`, `sys.exit` absent); `ingest_all` returns the consistency report or `None` (`:170-239`).
- Confirmed: `FileRouter.route` catches `OSError` on each move and only logs it (`scripts/rag/ingestion/file_routing.py:45-101`, `except OSError` at `:59`, `:84`, `:99`), so a post-commit routing failure is not part of any returned result and no journal exists anywhere in the repository (grep `journal` in `scripts/`: PRAGMA statements only).
- Confirmed (issue "Not verified"): the aggregation misses grouping rejections. `ingest_all` groups and routes rejected files without producing an `IngestUrlResult` (`:194-195`), then sums only processed-group results (`:215-221`), so chunks rejected by group-level atomicity are never counted as failed.
- Resolved this cycle (issue Unresolved Question, operational dependency inspection): production has no scheduler entry for ingestion — `/etc/systemd/system/` and the crontabs contain no ingester invocation; `deploy/setup_services.sh:283-285` prints manual `uv run --frozen --no-dev python -m rag.ingestion.ingester` commands with no exit-code handling. So the exit code is consumed by the operator shell today; no existing caller needs updating, and the repo's only exit-code convention is the chunk stage's 0/1 rule (`scripts/rag/ingestion/chunk_splitter.py:677`).
- Resolved this cycle (owner decision): exit codes stay 0/1 only — a confirmed inconsistency shares code `1` with rejected groups and unavailable verification; no additional value is introduced. Consistency verification uses the existing unavailable state only, no timeout mechanism is added. The routing journal is `rag-src/journal.jsonl` (one entry per move attempt, append-only JSONL), and a destination conflict keeps the existing destination name and records `skipped_conflict` in the journal.
- Confirmed (issue "Required Changes", last item): no unused transaction parameter exists in `scripts/rag/ingestion/transaction_commit.py` — `TransactionManager.commit` takes no transaction argument (`:39-60`), so the requirement is satisfied by the current code and no row is created for it.

## Problem
Automation sees exit code 0 for failed groups or unverified consistency, and a committed-but-unrouted artifact has no recorded state or retry path: the run result carries no routing-failure count, and the only record of a move failure is a log line.

## Reason for Change
Schedulers and operators cannot trust the process status, and recovery from a partial routing failure is manual.

## Implementation Intent
`ingest_all()` returns a structured run summary whose counts include grouping rejections and routing failures; `main()` derives an int exit code from it (0 only when every group succeeded, verification was verified, and no routing failed) and calls `sys.exit(main())`; `FileRouter.route()` returns structured per-file results including `db_committed_routing_pending`, and records each attempt in `journal.jsonl` so a retry is idempotent under the documented conflict rule.

## Requirements
- `REQ-001`: `ingest_all()` returns a structured run summary: successful and failed groups and chunks, embedding failures, rolled-back chunks, and routing failures. Chunks of a rejected generation are counted as failed while the original cause (`parse_failed`, `validation_failed`, `storage_failed`, `GROUP_VALIDATION_FAILED`) is preserved per group.
- `REQ-002`: `main()` returns an int and `sys.exit(main())` is used. Exit `0` only for full success; exit `1` for any rejected group, for unavailable or failed required consistency verification, and for a confirmed inconsistency (owner decision: no separate code value); routing failures also exit `1`. The codes are documented and stable for schedulers.
- `REQ-003`: `FileRouter.route()` returns structured per-file results including `db_committed_routing_pending`, backed by an append-only JSONL journal in `rag-src/journal.jsonl`; retry is idempotent (no duplicate DB rows) and destination conflicts follow the documented rule: existing destination name is kept and the attempt is recorded as `skipped_conflict`.
- `REQ-004`: No unused transaction parameters remain once the commit boundary is final — satisfied by the current code (`scripts/rag/ingestion/transaction_commit.py:39-60` has no transaction argument); no target row.
- `REQ-005`: Tests cover each acceptance criterion, including move-failure injection, rejected-group counting, the three verification states, and retry idempotency.
- `REQ-006`: Document the ingestion exit codes and the routing recovery procedure in the task-mapped ingestion documents.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261207: every row
`Verified`, paths audited by `finalize_plan.py`; post-freeze overlap check reported 5 findings
(`scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`,
`tests/rag/ingestion/test_ingester.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`,
`docs/00_index.md`) — all judged compatible per Assumptions. See
`rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze).
Amended 2026-12-09 (scope): added tests/rag/ingestion/test_rag_ingester.py — The pin at `tests/rag/ingestion/test_rag_ingester.py:579` asserts the return shape the run summary replaces; a read-only reference row cannot keep that pin green under the summary design, so it is moved to a modification target by the Step 3a adversarial verification (owner decision, 20261209)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Add the structured run-summary dataclass, count grouping rejections and routing failures in `ingest_all`, derive the int exit code in `main()` from the summary, and pass `sys.exit(main())` | `main()` returns `None` and discards the result (`scripts/rag/ingestion/ingester.py:501-524`); the aggregation sums only processed groups (`:215-221`) while grouping rejections are routed without a result (`:194-195`) | REQ-001, REQ-002, AC-1, AC-2 | Module read this cycle | `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `scripts/rag/ingestion/file_routing.py` | Return structured per-file routing results including `db_committed_routing_pending`; append one journal entry per move attempt to `journal.jsonl`; apply the documented conflict rule; keep `shutil.move` as the move mechanism | `route()` currently returns `None` and logs each `OSError` only (`scripts/rag/ingestion/file_routing.py:45-101`, `:59`, `:84`, `:99`); no journal exists in `scripts/` | REQ-003, AC-3 | Module read this cycle | `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `tests/rag/ingestion/test_ingestion_summary.py` | Create: failure-injection tests for move failures, rejected-group counting, the three verification states, exit-code derivation, and retry idempotency (no duplicate DB rows) | No exit-code, journal, or retry-idempotency test exists today in `tests/rag/ingestion/` | REQ-005, AC-1, AC-2, AC-3 | New file | `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Update the routing pins to read the structured route result; keep the sidecar and mixed-routing pins consistent with the journal entry | Pins at `tests/rag/ingestion/test_ingester.py:190-193` (sidecar read helper), `:852-857` (mixed routing), `:998-1011` (unknown reason routing) observe `route()` through its current `None` return | REQ-003, REQ-005, AC-3 | Lines read this cycle | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/integration/test_ingestion_e2e.py` | Update the `ingest_all()` return-shape pins for the summary; keep the implementation-shape pin on `FileRouter.route` (it asserts `shutil.move` remains in the source) | Pins at `tests/integration/test_ingestion_e2e.py:48-50` (None on no files — the file's only return-value assertion; the former citation `:86-87` is a comment and call, not a pin, corrected this cycle), and the `inspect.getsource(FileRouter.route)` pin at `:135-143` | REQ-001, REQ-003, REQ-005, AC-1, AC-3 | Lines read this cycle | `tests/integration/test_ingestion_e2e.py` | Verified |
| `tests/integration/test_capacity_policy_invariant.py` | Update the capacity-refusal pin so the refusal is reported through the summary (zero processed groups) instead of a bare `None` | The pin at `tests/integration/test_capacity_policy_invariant.py:258` asserts `ingest_all(capacity=...) is None`, the shape the summary replaces | REQ-001, REQ-005, AC-1 | Line read this cycle | `tests/integration/test_capacity_policy_invariant.py` | Verified |
| `docs/21_rag/rag_05_02-execution-guide.md` | Document the ingestion run-level exit status next to the existing chunk-stage exit-status paragraph | `:46` pins the current behavior: the ingester "does not auto-abort, so inspect the exit code and the logged ERROR", with no ingestion exit-status section | REQ-002, REQ-006, AC-2, AC-4 | Line read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Document the structured routing result, the journal, and the retry and conflict rules | `:105-118` describe routing as logging-only behavior for move failures and sidecar writing | REQ-003, REQ-006, AC-3, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/00_index.md` | Add a "Document References by Task" row for the ingestion exit-status and routing-recovery task scope | No task row maps `docs/21_rag/rag_05_02-execution-guide.md` (grep `rag_05_02` in `docs/00_index.md` returned zero matches) | REQ-006, AC-4 | `docs/00_index.md` grep this cycle | N/A: documentation row | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | Move from Reference Files: update the capacity-refusal return-shape pin at `:579` (`assert report is None`) to read the run summary; keep the no-op and side-effect pins (`:249`, `:566-574`) green | The pin at `tests/rag/ingestion/test_rag_ingester.py:579` asserts the return shape the run summary replaces; a read-only reference row cannot keep that pin green under the summary design, so it is moved to a modification target by the Step 3a adversarial verification (owner decision, 20261209) | REQ-001 / AC-1 | Pin at `tests/rag/ingestion/test_rag_ingester.py:579` (`assert report is None`), line read this cycle | `tests/rag/ingestion/test_rag_ingester.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/exceptions.py` | `IngestionFailureReason` is the existing closed vocabulary whose values the summary must preserve per group | REQ-001 |
| `scripts/db/models.py` | `RagConsistencyReport` and `FindingSeverity` are the shapes the exit-code rule reads; no field is added | REQ-002 |
| `scripts/rag/ingestion/document_manager.py` | `check_consistency()` is the verification entry the exit code reads (`:130-139`, returns `None` on `sqlite3.OperationalError`/`sqlite3.DatabaseError`/`ValueError`); its pre-existing vulture findings are out of scope | REQ-002 |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Thirteen call-site pins of `ingest_all()` that observe file and DB side effects (`:252`, `:299`, `:380`, `:440`, `:537`, `:552`, `:599`, `:623`, `:669`, `:693`); behavior preserved, executed as impact-based regression | REQ-001, REQ-005 |
| `tests/rag/ingestion/test_rag_ingester_callback.py` | Pins that `on_ingest_complete` runs exactly once per run and that a callback failure does not break `ingest_all` (`:83-126`); must stay green | REQ-001 |
| `config/ingester.toml` | The journal path derives from the existing `rag_src_dir` key; no new configuration key is added | REQ-003 |
| `deploy/deploy.sh`, `deploy/setup_services.sh` | Read-only operational check: `setup_services.sh:283-285` prints the manual ingestion commands with no exit-code handling; `deploy.sh:170` copies `config/ingester.toml` | REQ-002, operational dependency inspection |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | The file-lifecycle claim that names `registered/` and `failed/` (`:35`); read to keep the journal wording consistent, not modified by this Plan | REQ-003, REQ-006 |

## Acceptance Criteria
- AC-1: The summary counts equal the committed rows and the routed files, including chunks of a rejected generation and routing failures, with the original failure cause preserved (REQ-001).
- AC-2: Full success exits `0`; any rejected group, unavailable or failed verification, confirmed inconsistency, or routing failure exits `1`; the codes are documented (REQ-002).
- AC-3: A file-move failure is visible in the run result as `db_committed_routing_pending` plus a journal entry; a retry completes routing without duplicate DB rows, and a destination conflict keeps the existing name and records `skipped_conflict` (REQ-003).
- AC-4: Tests exist for each acceptance item, including failure injection and retry idempotency, and the whole suite plus the changed-path gates pass (REQ-005).

## Tests
- Failure-injection and exit-code tests in `tests/rag/ingestion/test_ingestion_summary.py` (REQ-005, AC-1, AC-2, AC-3): a move failure produces `db_committed_routing_pending` and a journal entry; a rejected group is counted as failed with its original cause; each verification state maps to the documented exit code; a retry of a journaled move does not re-insert DB rows.
- Routing-result pins in `tests/rag/ingestion/test_ingester.py` (REQ-003, REQ-005, AC-3).
- Return-shape pins in `tests/integration/test_ingestion_e2e.py` and the capacity-refusal pin in `tests/integration/test_capacity_policy_invariant.py` (REQ-001, REQ-005, AC-1).
- Ingestion regression tests: existing `tests/rag/ingestion/` suite (including `tests/rag/ingestion/test_rag_ingestion_pipeline.py` and `tests/rag/ingestion/test_rag_ingester_callback.py`) plus `tests/integration/test_ingestion_e2e.py`; whole-suite run and changed-path gates per `rules/toolchain.md`.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": the task rows "Ingestion pipeline run
(execute commands, file lifecycle)" and "ingester.py changes / API reference"
(`docs/00_index.md:185`, `:188`) map `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`
and `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, but no task row maps
`docs/21_rag/rag_05_02-execution-guide.md` (grep `rag_05_02` in `docs/00_index.md` returned zero
matches), so this Plan adds one mapping row for the ingestion exit-status and routing-recovery
task scope (REQ-006, AC-4). The pinned claims to update are
`docs/21_rag/rag_05_02-execution-guide.md:46` (no ingestion exit status),
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:105-118` (routing described as
logging-only), and the new `docs/00_index.md` row. The chunk-stage exit-status paragraph
(`docs/21_rag/rag_05_04-error-handling-reference.md:44-51`) already states the 0/1 convention for
the chunk stage and is not modified; the ingestion section cites the same convention.

## Assumptions
- The run summary is a new dataclass in `scripts/rag/ingestion/ingester.py` that carries counters plus the consistency report, so the exit-code rule can be derived in `main()` from one object; `IngestUrlResult` keeps its current fields and pins. Alternative considered: extend `IngestUrlResult` with routing fields — rejected because its pins at `tests/rag/ingestion/test_ingester.py` and the ADR-cited capacity test observe per-URL results, not run-level counts.
- Exit codes are `0` and `1` only, per the owner decision this cycle; a confirmed inconsistency shares `1`. Alternative considered: a reserved `2` for confirmed inconsistency — rejected by the owner's choice and because the repository convention has no third value (`scripts/rag/ingestion/chunk_splitter.py:677`).
- The journal is one append-only JSONL entry per move attempt with `run_id`, `timestamp`, `source`, `destination`, `status` (`moved`, `failed`, `skipped_conflict`), and `failure_reason`; `run_id` is the process id plus run start time. Retry is idempotent because an attempt recorded as `moved` is never re-attempted, and the DB rows for an already-committed group are not re-inserted (the commit path is unchanged). Alternative considered: a DB table for routing state — rejected by the owner's choice (no schema change).
- The journal path derives from the existing `rag_src_dir` configuration value (`config/ingester.toml`), so no new configuration key is introduced.
- The destination-conflict rule is: if the destination name already exists, the existing file is kept, the attempt is recorded as `skipped_conflict`, and the incoming file stays where it is; a same-content duplicate is recorded as `skipped_conflict` with the existing journal entry for that name. This is the documented rule the tests pin.
- The exit code reflects the verification state read from the existing report: `None` (check failed) is unavailable and exits `1`; findings-based inconsistency exits `1`; a verified clean report is the only `0` path. No timeout mechanism is added per the owner decision.
- Post-freeze overlap check (`finalize_plan.py --stage post-freeze`, 5 findings, all judged compatible
  here): the generation-lifecycle plan (issue `20261125-093151_ragrem006_rag-artifact-generations`) also
  targets `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`,
  `tests/rag/ingestion/test_ingester.py`, and `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` —
  generation-scoped naming, pointer activation, active-generation resolution, and integer sidecar values
  there; run summary, exit code, journal, and conflict rule here. Different responsibilities of the same
  modules, additive in both directions, and sequenced by this Plan's dependency.
  `docs/00_index.md` is targeted by five Frozen Plans, each adding its own task-scope mapping row; the
  ingestion exit-status and routing-recovery row named by this Plan is not claimed by any of the other
  four — additive, no contradiction.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | How production schedulers call ingestion and whether they honor the exit code (issue Unresolved Question) | None remaining: `/etc/systemd/system/` and crontabs contain no ingester entry; `deploy/setup_services.sh:283-285` prints manual commands with no exit-code handling | Resolved this cycle: manual invocation only, no existing caller to update; the exit-code rule is documented for future schedulers | False |
| UNK-02 | The exit code value for a confirmed post-ingestion inconsistency (issue Unresolved Question) | None remaining: owner decision this cycle — `0`/`1` only, sharing `1` with rejected groups and unavailable verification | Resolved this cycle; recorded as an Assumption | False |
| UNK-03 | Whether the requirement's "timed-out" verification state exists in code | None remaining: `check_consistency()` has no timeout mechanism (`scripts/rag/ingestion/document_manager.py:130-139`); the `timed_out` vocabulary belongs to the structured-probes plan | Resolved this cycle by the owner decision: implement with the existing unavailable state only | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify | CLI entry `main()` becomes the exit-code source; pins in `tests/rag/ingestion/test_ingester.py`, `tests/integration/test_ingestion_e2e.py`, `tests/integration/test_capacity_policy_invariant.py`; MCP ingestion path reads `ingest_all`; also targeted by the generation-lifecycle plan | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | Consumers: `ingester.py` call sites (`:485`, `:492`); the implementation-shape pin in `tests/integration/test_ingestion_e2e.py:135-143`; ops tooling reading `failed/` and the new `journal.jsonl` | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_summary.py` | Create | Test-only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Test-only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_ingestion_e2e.py` | Modify | Test-only | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_capacity_policy_invariant.py` | Modify | Test-only; ADR-cited in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:340,365` | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_02-execution-guide.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Docs consistency gates | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Docs index consistency checks | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |

## Design
Path B classification: the run summary and the routing result are read by the CLI entry, the MCP
ingestion path, pinned tests including an ADR-cited capacity invariant, and two documentation
claims, and the exit code is an observable process contract for schedulers, so full inspection was
performed.

Architecture: the summary and the exit-code derivation live in `scripts/rag/ingestion/ingester.py`
because it already owns the run loop and the consistency report; `scripts/rag/ingestion/file_routing.py`
owns the journal and the conflict rule because it is the only module that performs moves; the commit
boundary in `scripts/rag/ingestion/transaction_commit.py` is unchanged, which is what makes the
`db_committed_routing_pending` state meaningful — routing failures occur strictly after a successful
commit. No import cycle is introduced (`file_routing` is a leaf of the ingestion layer; `ingester`
imports it).

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — Summary shape**: a new run-summary dataclass in `scripts/rag/ingestion/ingester.py` with
  counters plus the consistency report; `IngestUrlResult` keeps its fields so its pins and the ADR-cited
  capacity test stay valid. Grouping rejections are recorded as one entry per rejected file with the
  original `IngestionFailureReason`, so the cause is preserved rather than collapsed into a count.
  Alternative considered: keep returning `RagConsistencyReport | None` and derive counts in `main()` —
  rejected because `main()` cannot see grouping rejections that never produced a result.
- **D2 — Exit-code rule (owner decision)**: `0` only when every group succeeded, the verification state
  is verified, and no move failed; `1` otherwise. Alternative considered: separate values per failure
  class — rejected by the owner's choice; the exit code stays stable for schedulers with two values.
- **D3 — Journal (owner decision)**: append-only `journal.jsonl` under `rag-src/`, one entry per move
  attempt, written by `FileRouter.route()`. Idempotency comes from the recorded `moved` status, so a
  retried run never re-attempts a completed move and never re-inserts rows. Alternative considered: a DB
  table for routing state — rejected by the owner's choice and by the DB-schema scope boundary.
- **D4 — Conflict rule (owner decision)**: existing destination name is kept and the attempt is recorded as
  `skipped_conflict`; the incoming file is not overwritten. Alternative considered: overwrite with the new
  artifact — rejected because it would destroy the evidence of the first run.
- **D5 — Verification state**: only the existing states are used (`None` means unavailable); no timeout is
  measured. Alternative considered: add a timeout knob to `config/ingester.toml` — rejected by the owner's
  choice; the `timed_out` vocabulary belongs to the structured-probes plan and is not implemented here.

Consumer scan results (`tools/scan_change_consumers.py`, seeds `FileRouter`, `IngestUrlResult`,
`RagIngester.ingest_all`):
- `FileRouter`: consumers are `scripts/rag/ingestion/ingester.py` (`:31`, `:135`, `:485`, `:492`, target
  row) and `tests/integration/test_ingestion_e2e.py:135-143` (implementation-shape pin, target row).
- `IngestUrlResult`: consumers are `scripts/rag/ingestion/ingester.py` (target row) and the ADR-cited
  `tests/integration/test_capacity_policy_invariant.py` (`:258`, target row through the refusal-shape
  change); `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:111` names the factory method (corrected
  this cycle; `:106` is the section heading) — target row.
- `RagIngester.ingest_all`: consumers are `scripts/rag/ingestion/ingester.py:522` (target row),
  `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`,
  `tests/rag/ingestion/test_rag_ingestion_pipeline.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`,
  `tests/integration/test_ingestion_e2e.py` — the three pins that read the return value are target rows;
  the side-effect pins are `not affected: behavior preserved`.
- The consistency report is read through `scripts/rag/ingestion/document_manager.py:130-139` (reference row).

Predictable fallout check:
- Module size: all Python targets below the 32768 B gate (largest `scripts/rag/ingestion/ingester.py`
  22311 B; `file_routing.py` 5552 B) — `not affected: no split row`.
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: the return-value pins (`tests/integration/test_ingestion_e2e.py:48-50` (the file's only return-value assertion), `tests/integration/test_capacity_policy_invariant.py:258`, `tests/rag/ingestion/test_rag_ingester.py:579` (added to target rows by the 2026-12-09 amendment)),
  the routing pins
  (`tests/rag/ingestion/test_ingester.py:190-193`, `:852-857`, `:998-1011`), and the
  `inspect.getsource(FileRouter.route)` shape pin (`tests/integration/test_ingestion_e2e.py:141`) are all
  target rows updated in the same release unit.
- Tool inventory / generated blocks: no public tool name or input schema changes — `not affected`.
- Radon: targets are grade A or B except `RagIngester.ingest_url_group` D(21), `RagIngester.ingest_all`
  C(14), `TransactionManager.commit` C(12), `FileRouter.route` B(10), `FileRouter` B(7), and
  `FileRouter.write_error_metadata` B(7). The summary counters in `ingest_all` and the journal write in
  `route` must not push either past grade C — the validation plan runs `radon cc` on every changed path,
  and `ingest_url_group` is not modified by this Plan.

Operational dependency inspection: no production scheduler entry exists for ingestion
(`/etc/systemd/system/`, crontabs: no ingester match); `deploy/setup_services.sh:283-285` documents the
manual command without exit-code handling, and `deploy/deploy.sh:170` copies `config/ingester.toml`.
`config/ingester.toml` has no journal or timeout key, and the journal path derives from the existing
`rag_src_dir`, so no configuration change is required; `deploy.sh` impact is file sync only.

Historical: the routing behavior is locked by the implementation-shape pin
(`tests/integration/test_ingestion_e2e.py:135-143`, `shutil.move` must remain in `FileRouter.route`) and
by the characterization pins for `failed/` routing and sidecar writing in
`tests/rag/ingestion/test_ingester.py`; the retryable behavior for transient DB errors (files stay in
`chunk/`) is pinned at `tests/rag/ingestion/test_ingester.py:1442-1444` and must stay green, so this Plan adds
journal behavior to those locks rather than replacing them.

## Implementation steps
1. **Phase 1: Run summary and routing result**
   - [ ] Structured run summary with grouping-rejection and routing-failure counters, cause preserved per group (REQ-001, AC-1; `scripts/rag/ingestion/ingester.py`)
   - [ ] Structured per-file routing results including `db_committed_routing_pending`, append-only `journal.jsonl` writes, and the documented conflict rule (REQ-003, AC-3; `scripts/rag/ingestion/file_routing.py`)
2. **Phase 2: Exit code**
   - [ ] `main()` returns an int derived from the summary (0 only for full success with verified consistency and no routing failure; 1 otherwise) and `sys.exit(main())` is used (REQ-002, AC-2; `scripts/rag/ingestion/ingester.py`)
   - [ ] Confirm the commit boundary has no unused transaction parameter, which the current code already satisfies (REQ-004, AC-4; `scripts/rag/ingestion/ingester.py` row, no file change)
3. **Phase 3: Tests**
   - [ ] Create failure-injection, exit-code, and retry-idempotency tests (REQ-005, AC-1, AC-2, AC-3; `tests/rag/ingestion/test_ingestion_summary.py`)
   - [ ] Update the routing pins, the return-shape pins, and the capacity-refusal pin (REQ-003, REQ-005, AC-1, AC-3; `tests/rag/ingestion/test_ingester.py`, `tests/integration/test_ingestion_e2e.py`, `tests/integration/test_capacity_policy_invariant.py`)
   - [ ] Move from Reference Files: update the capacity-refusal return-shape pin at `:579` (`assert report is None`) to read the run summary; keep the no-op and side-effect pins (`:249`, `:566-574`) green (REQ-001; `tests/rag/ingestion/test_rag_ingester.py`) — amendment 2026-12-09
4. **Phase 4: Documentation, deployment verification, and gates**
   - [ ] Document the ingestion exit codes and the routing recovery procedure, and add the task-mapping row (REQ-006, AC-2, AC-4; `docs/21_rag/rag_05_02-execution-guide.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/00_index.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path, including `radon cc` on `scripts/rag/ingestion/ingester.py` and `scripts/rag/ingestion/file_routing.py`; deployment check: `deploy.sh` copies `config/ingester.toml` and rsyncs `scripts/` with no entry or service change, and no production scheduler entry depends on the exit code today

### Release units
**Unit**: summary and exit code with the routing result | **Phases**: 1, 2, 3 | **Reason**: the exit code is derived from routing-failure counts that only exist after the structured route result lands, and the return-shape pins in `tests/integration/test_ingestion_e2e.py` and `tests/integration/test_capacity_policy_invariant.py` break until the summary exists; phase 2 cannot be validated alone.

**Unit**: routing recovery with its documentation | **Phases**: 1, 3, 4 | **Reason**: the journal and the conflict rule are observable through the new tests and the documented recovery procedure; the documentation row and the pins describe the same contract, so a phase cannot be validated alone until the other lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Unit plus exit-code derivation | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_ingester.py` | Pass |
| `scripts/rag/ingestion/file_routing.py` | Unit with move-failure injection and conflict rule | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py` | Pass |
| Return-shape pins | Regression | `uv run pytest tests/integration/test_ingestion_e2e.py tests/integration/test_capacity_policy_invariant.py` | Pass |
| Non-target consumers | Regression | `uv run pytest tests/rag/ingestion/` | Pass |
| `docs/*.md` rows | Docs consistency gates | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Complexity gate | Radon on changed paths | `uv run radon cc -s scripts/rag/ingestion/ingester.py scripts/rag/ingestion/file_routing.py` | `ingest_all` and `FileRouter.route` stay at or below grade C |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines; module-size gate passes on changed paths |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's Python targets — `scripts/rag/ingestion/file_routing.py` 85%; `scripts/rag/ingestion/ingester.py` is in the pyproject coverage `omit` list and is verified through its integration tests instead. The batch run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%. The Vulture run on this cycle's Python targets reported only the two pre-existing findings in `scripts/rag/ingestion/document_manager.py:117,119` (out of this Plan's scope, reference row); Bandit on `scripts/rag/ingestion/` reported only the pre-existing single low-severity finding recorded in the batch baseline.

## Risks
- **Risk**: changing the `ingest_all()` return type breaks callers that read the consistency report, including the ADR-cited capacity invariant → **Mitigation**: the summary carries the report, the three return-value pins are target rows updated in the same release unit, and the ADR citation names the test file, not the return shape; the invariant assertion is rewritten to read the summary.
- **Risk**: a journal entry can be written when the move fails, so a naive retry re-attempts a move whose destination already exists and could overwrite evidence → **Mitigation**: the documented conflict rule keeps the existing name and records `skipped_conflict`; failure-injection tests pin both the conflict path and the no-overwrite behavior.
- **Risk**: exit code `1` for a confirmed inconsistency collapses distinct outcomes for an operator that wants to distinguish them → **Mitigation**: accepted by the owner decision; the distinction remains observable in the summary and the log, and the exit-code table documents which conditions map to `1`.
- **Risk**: `FileRouter.route` (grade B, 10) can gain complexity from the journal and conflict branches → **Mitigation**: the journal write is one helper call and the conflict check is a single existence test; `radon cc` is re-run in the validation plan.
- **Risk**: `deploy.sh` rsyncs `scripts/` but not `rag-src/`, so a production run with the new journal code writes the journal into the data directory on first run → **Mitigation**: the directory already exists in production (`/opt/llm/rag-src/` with empty `chunk/` and `registered/`), so journal creation is a file write in an existing directory; the deployment check confirms no entry or service change is needed.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Run summary and routing result | Completed | — | 20261209-125833 | rows 1-2 |
| 2 | Phase 2: Exit code | Completed | — | 20261209-125833 | rows 1-2 |
| 3 | Phase 3: Tests | Completed | — | 20261209-125833 | rows 3-6, 10 (row 10 added by the 2026-12-09 amendment; Notes corrected to include it) |
| 4 | Phase 4: Documentation, deployment verification, and gates | Completed | — | 20261209-125833 | rows 7-9. Gates run in this pass: check_plan_target_rows.py, check_plan_citations.py, detect_stale_references.py per document, check_workitem_structure.py, append_plan_work_items.py, check_workitem_traceability.py --plan-coverage. Stale line citations corrected in the plan this cycle; `docs/00_index.md` task row confirmed absent by grep (zero matches). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-125833_01_scripts_rag_ingestion_ingester.py.md | 1,2,4 | Procedure | Completed | — | — |
| implementations/20261209-125833_02_scripts_rag_ingestion_file_routing.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261209-125833_03_tests_rag_ingestion_test_ingestion_summary.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-125833_04_tests_rag_ingestion_test_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-125833_05_tests_integration_test_ingestion_e2e.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-125833_06_tests_integration_test_capacity_policy_invariant.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-125833_07_docs_21_rag_rag_05_02-execution-guide.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-125833_08_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-125833_09_docs_00_index.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-125833_10_tests_rag_ingestion_test_rag_ingester.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-021943
- **Evidence revision**: `e1f441e4220edb2f322db9dc63819d84c816e23e` — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_ingester.py`, `tests/integration/test_ingestion_e2e.py`, `tests/integration/test_capacity_policy_invariant.py`, `docs/21_rag/rag_05_02-execution-guide.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/00_index.md`, `tests/rag/ingestion/test_rag_ingester.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (structured summary from `ingest_all()`, count every chunk of a rejected generation as failed while keeping the original cause); Background (confirmed): `main()` discards the result (`scripts/rag/ingestion/ingester.py:501-524`), the aggregation sums only processed groups (`:215-221`) while grouping rejections produce no result (`:194-195`); Acceptance Criteria (summary counts match committed rows and routed files) | `scripts/rag/ingestion/ingester.py` | 1, 2, 4 | AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-002 | Required Changes (`main()` returns an int, `sys.exit(main())`, non-zero for rejected groups and unavailable or failed verification); exit-code values resolved this cycle by the owner decision (0/1 only, confirmed inconsistency shares 1); `timed_out` excluded per the owner decision (no timeout mechanism in `scripts/rag/ingestion/document_manager.py:130-139`) | `scripts/rag/ingestion/ingester.py` | 1, 2, 4 | AC-1, AC-2 | `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-003 | Required Changes (structured routing results including `db_committed_routing_pending`, recoverable routing journal, idempotent retry, deterministic destination conflict rule); Background (confirmed): `route()` returns None and only logs each `OSError` (`scripts/rag/ingestion/file_routing.py:45-101`, `:59`, `:84`, `:99`); journal location and conflict rule resolved this cycle by the owner decision | `scripts/rag/ingestion/file_routing.py` | 1, 4 | AC-3 | `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-005 | Testing Expectations (failure-injection tests for move failures, rejected groups, and consistency states; retry idempotency tests); evidence: no exit-code, journal, or retry-idempotency test exists today in `tests/rag/ingestion/` | `tests/rag/ingestion/test_ingestion_summary.py` | 3 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-003 | Testing Expectations; evidence: the routing pins at `tests/rag/ingestion/test_ingester.py:190-193`, `:852-857`, `:998-1011` observe `route()` through its current None return | `tests/rag/ingestion/test_ingester.py` | 3 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item); evidence: the routing pins at `tests/rag/ingestion/test_ingester.py:190-193`, `:852-857`, `:998-1011` observe `route()` through its current None return | `tests/rag/ingestion/test_ingester.py` | 3 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-001 | Testing Expectations (ingestion regression tests); evidence: the return-shape pin at `tests/integration/test_ingestion_e2e.py:48-50` and the implementation-shape pin at `:135-143` pin the current behavior | `tests/integration/test_ingestion_e2e.py` | 3 | AC-1, AC-3 | `tests/integration/test_ingestion_e2e.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (structured routing results); evidence: the implementation-shape pin at `tests/integration/test_ingestion_e2e.py:135-143` asserts `shutil.move` stays in `FileRouter.route` | `tests/integration/test_ingestion_e2e.py` | 3 | AC-1, AC-3 | `tests/integration/test_ingestion_e2e.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (ingestion regression tests, whole-suite run and changed-path gates) | `tests/integration/test_ingestion_e2e.py` | 3 | AC-1, AC-3 | `tests/integration/test_ingestion_e2e.py` | Explicit in issue |
| REQ-001 | Testing Expectations; evidence: the ADR-cited pin at `tests/integration/test_capacity_policy_invariant.py:258` asserts the bare None refusal shape | `tests/integration/test_capacity_policy_invariant.py` | 3 | AC-1 | `tests/integration/test_capacity_policy_invariant.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item) | `tests/integration/test_capacity_policy_invariant.py` | 3 | AC-1 | `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |
| REQ-002 | Documentation Impact (document the ingestion exit codes); evidence: `docs/21_rag/rag_05_02-execution-guide.md:46` pins the current ingestion behavior with no exit-status section, and `docs/00_index.md` has no task row mapping this document | `docs/21_rag/rag_05_02-execution-guide.md` | 4 | AC-2, AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact (task-mapped ingestion documents); evidence: grep `rag_05_02` in `docs/00_index.md` returned zero matches | `docs/21_rag/rag_05_02-execution-guide.md` | 4 | AC-2, AC-4 | N/A | Explicit in issue |
| REQ-003 | Documentation Impact (the routing recovery procedure); evidence: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:105-118` describes routing as logging-only for move failures | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-3, AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact (task-mapped ingestion documents, `docs/00_index.md:185`) | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-3, AC-4 | N/A | Explicit in issue |
| REQ-006 | Documentation Impact; evidence: no task row maps `docs/21_rag/rag_05_02-execution-guide.md`, so the Plan adds one mapping row | `docs/00_index.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-09: The pin at `tests/rag/ingestion/test_rag_ingester.py:579` asserts the return shape the run summary replaces; a read-only reference row cannot keep that pin green under the summary design, so it is moved to a modification target by the Step 3a adversarial verification (owner decision, 20261209) | tests/rag/ingestion/test_rag_ingester.py | Phase 3 | AC-1 | tests/rag/ingestion/test_rag_ingester.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-125833 -->
