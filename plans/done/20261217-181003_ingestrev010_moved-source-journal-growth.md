## Goal
- Read the routing journal once per run instead of once per `route()` call, report journal damage with one warning per run, and give `journal.jsonl` a documented place in the file lifecycle with an explicit manual deletion policy, without changing any routing decision and without inventing a numeric retention default.

## Priority
Medium

## Scope
- **In-Scope** (Option B of the Issue for retention, recommendation taken in UNK-01):
  - `scripts/rag/ingestion/file_routing.py`: cache the already-moved set per run (loaded on first use, extended with each successfully appended `moved` entry, dropped by a new `FileRouter.begin_run()`); make `append_journal_entry` report whether the line was written; log one WARNING per load naming the journal and the number of unparsable lines.
  - `scripts/rag/ingestion/ingester.py`: `RagIngester.ingest_all` calls `self._file_router.begin_run()` where it already resets its per-run routing counters.
  - Tests for the single read, the honored appended entry, the per-run reset, the damaged line and the existing skip.
  - Documentation: a `journal.jsonl` row in the File Lifecycle table with its deletion policy and the manual truncation condition, and the read/damage/retention statements in the ingester doc.
- **Out-of-Scope**: any automated retention, rotation, compaction or numeric default (needs approval; SHARED-006 gates numeric defaults); Option A (pruning entries whose source no longer exists would change the decision for a source path that reappears, see UNK-02) and Option C (replacing the journal by a filesystem check); the journal entry schema and `run_id`; whether a repeated `skipped_conflict` should stop appending or become a failure (the documented contract is one line per attempt, UNK-03); the sidecar write path and the `route()` result shape (ingestrev009); `registered/` and `failed/` retention; the chunk generation lifecycle; `scripts/db/`.
- **Dependencies**: after the ingestrev009 Plan, which edits the same `route()` loop (the rename, the extracted sidecar write, the new result field).
  - **Depends on**: plans/20261217-180831_ingestrev009_error-metadata-write-observability.md | phase 3 | that phase rewrites the `route()` body this Plan changes at its first statements and at `_record_attempt`; this Plan starts from the final shape

## Background
`FileRouter` (`scripts/rag/ingestion/file_routing.py`) makes retried runs idempotent with an append-only journal `rag-src/journal.jsonl`. `route()` calls `_journal_moved_sources(journal_path)` first: it reads the whole file, parses every line with `orjson.loads`, skips unparsable lines without any signal and returns the sources whose status is `moved`; `route()` consults the set before each move. `append_journal_entry` appends one JSON line per attempt and logs and ignores a write failure. The journal grows by one line per attempt, including each repeat of a `skipped_conflict` (the source stays in `chunk/`, so it is attempted and appended again every run, and `exit_code()` treats a conflict as success).

Verified at the evidence revision:
- `FileRouter` is constructed once per `RagIngester` instance (`RagIngester.__init__`), not per run; `route()` is called from three sites in `ingest_url_group` (skip, partial-failure, commit) and once per grouping-rejection batch, so a run with `G` groups reads the journal up to about `2G + 1` times.
- No code under `scripts/` references `journal.jsonl` other than `file_routing.py`; `config/ingester.toml` has no key for it.
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` File Lifecycle table lists the crawl artifact, the chunk artifacts and `registered/`; `journal.jsonl` is absent, and its Retention note names only `registered/`. `docs/21_rag/rag_01_system_overview.md` "Retention of `registered/`" states that cleanup needs a separate design decision.
- The existing test `test_retry_of_journalled_move_is_idempotent` (`tests/rag/ingestion/test_ingestion_summary.py`) covers the already-moved skip (a recorded move that leaves the file in place, retried through a fresh `FileRouter`, reports `moved` and appends no line); `test_destination_conflict_keeps_existing_name` covers the conflict rule; the removal of the `already_moved` skip therefore fails an existing test (the Issue's mutation expectation is met).

Step 2 corrections and additions to the Issue's wording:
- Line numbers drifted by a few lines; the claims hold.
- "Constructed once per ingestion run" is imprecise: once per `RagIngester`, so a cache must have an explicit per-run reset; the Plan adds `begin_run()` and calls it from `ingest_all` (a direct `ingest_url_group` caller keeps one lazy load per router, which is what the counting test asserts).
- The Issue cites `docs/21_rag/rag_05_02-execution-guide.md:46` for the retried-run guarantee; that line is the chunk-splitter usage, not the guarantee. The guarantee is stated in `rag_02_04` (the journal paragraph), which is the document this Plan edits.
- A new fact for the retention decision: a journal entry matters only while the recorded source path exists in `chunk/` (the skip test runs on paths being routed); an entry for a path that is gone cannot change a decision unless the same path reappears. This makes a documented operator truncation after a run that left `chunk/` empty safe, which Option B states.
- A cached set updated on every `moved` entry would change a decision when the journal append fails (today the next `route()` re-reads the file and does not see the entry); the cache is therefore extended only after a successful append.
- `uv run radon cc` reports `FileRouter.route` at C (14); `uv run mypy scripts` reports 503 source files; the ingestion tests collect 530 tests at HEAD `632771286`.
- Re-verification 20261218 (all fifteen recorded files unchanged since the evidence revision except `docs/21_rag/rag_01_system_overview.md`, whose only change is an unrelated crawl-artifact-name wording fix; this Plan reads that page and does not edit it, and its "Retention of `registered/`" section is unchanged): recorded baselines corrected — `uv run mypy scripts` reports 500 source files and `tests/rag/ingestion` collects 563 tests. Anchors re-confirmed: `append_journal_entry` at `file_routing.py:86` (the `journal_path.open("ab")` write at `:93-94`, the `except OSError` WARNING at `:95-100`); `route()` at `:112` with `journal_path = self._journal_path()` at `:125` and `already_moved = self._journal_moved_sources(journal_path)` at `:126`; `_journal_moved_sources` at `:245-259` (whole-file `read_bytes` at `:248`, silent `continue` on `orjson.JSONDecodeError` at `:255-257`); `_record_attempt` at `:261` with its `append_journal_entry` call at `:265`. `ingester.py`: `FileRouter` built in `RagIngester.__init__` at `:185`; `ingest_all` at `:224` resets `self._routing_results = []` at `:246` and `self._rolled_back_chunks = 0` at `:247`; the four `self._file_router.route(...)` call sites at `:399`, `:447`, `:523`, `:531`. File sizes match (11584 B, 26691 B). The three kept tests exist at `test_ingestion_summary.py:122`, `:151`, `:172`; `rag_02_01` lists three File Lifecycle paths and no journal row (`:30-37`) with the Retention note naming `registered/` only (`:40`); the `rag_02_04` journal paragraph (`:123-127`) states append-only, non-fatal write failure and no re-attempt of a `moved` entry. The dependent ingestrev009 plan is archived with its procedure batch `20261218-121230` (its seq 01 rewrites this Plan's touched statements in `route()` and `_record_attempt`; this Plan starts from that shape).

## Problem
- Read cost is proportional to the installation's lifetime history, repeated up to `2G + 1` times per run.
- Growth is unbounded and unowned: a permanent conflict appends a line every run while every run reports success.
- `journal.jsonl` is written under `rag-src/` but is absent from the File Lifecycle table and has no stated deletion policy.
- A truncated or damaged journal silently degrades to "no recorded moves", the state the mechanism exists to prevent, with no signal.

## Reason for Change
- The pipeline treats unbounded `rag-src/` growth as an explicit design decision; the journal never went through it.
- The cost and clarity problems are real even though nothing corrupts data today: the guarantee silently weakens as the file grows or is damaged.
- The ingestrev009 Plan and this one change the same loop; the second starts from the first's shape.

## Implementation Intent
Cache first, then document, as the Issue instructs. The router loads the journal lazily on the first routing decision of a run and keeps the moved set in memory, extended after each successful append; `begin_run()` drops it so the next `ingest_all` re-reads the file (UNK-04, recommendation taken). The load reports damage once. Retention is declared, not implemented (UNK-01, recommendation taken): the journal is a bounded-by-the-operator record, the Lifecycle table states that the pipeline never deletes it and when an operator may truncate it (when `chunk/` holds no file that an earlier run reported moved, normally after a run that left `chunk/` empty), and no numeric default is introduced. Option A and Option C are not taken because both can change the outcome for a source path that reappears in `chunk/`, a scenario no document describes (UNK-02).

## Requirements
- `REQ-001`: `FileRouter` loads the journal's moved set at most once per run: on the first `route()` after construction or after `begin_run()`; later `route()` calls in the same run reuse it; after a successful append of a `moved` entry the source is added to the in-memory set; a failed append adds nothing (same decisions as re-reading the file); `begin_run()` drops the set; `RagIngester.ingest_all` calls `begin_run()` where it resets its per-run routing counters.
- `REQ-002`: `append_journal_entry` returns `True` when the line was written and `False` after its existing WARNING for an `OSError`; its non-fatal behavior is unchanged.
- `REQ-003`: A journal load that meets unparsable lines logs exactly one WARNING for that load, naming the journal path and the number of unparsable lines; routing proceeds with the lines that parsed; an unreadable journal (`OSError` on read) keeps today's behavior (empty set) and is not newly warned about beyond what exists.
- `REQ-004`: Routing decisions are unchanged: the already-moved skip, the destination-conflict rule, the per-attempt `RoutingResult` and one journal line per attempt (including repeated conflicts) stay as documented; no retention, rotation or numeric default is added.
- `REQ-005`: Tests: (a) two `route()` calls on one `FileRouter` read the journal once and the second honors the entry the first appended; (b) `begin_run()` makes the next `route()` re-read the file, and a journal edited between runs is honored; (c) a journal with a truncated line still skips an already-moved source, logs exactly one warning for the load and does not raise; (d) a failed append does not mark the source moved for the next call; (e) the existing journal tests pass unmodified.
- `REQ-006`: Mutation checks recorded as evidence: removing the `already_moved` skip fails an existing test (recorded, not newly added); never refreshing the cache after an append fails (a); making `begin_run()` a no-op fails (b).
- `REQ-007`: Docs: `rag_02_01` adds a `journal.jsonl` row (Created By `file_routing.py` through `ingester.py`; Content: one line per move attempt; Deletion Policy: never deleted by the pipeline code, no automated retention; manual truncation or archiving is safe only when `chunk/` holds no file that an earlier run reported as moved) and names it in the Retention note; `rag_02_04` states when the journal is read (once per run), that a damaged line is warned about once per load and skipped, and the retention rule; `rag_01_system_overview.md` is read and left unchanged because the decision covers the journal only.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Modify | Per-run moved-set cache with `begin_run()`, `append_journal_entry` result, one damage warning | REQ-001 to REQ-004; AC-1 to AC-4 | Verified: `_journal_moved_sources` reads and parses the whole file on each `route()` call and skips bad lines silently; `append_journal_entry` swallows `OSError`; `FileRouter` has no per-run state; file is 11584 B; `route` is C (14) (checked in Step 3) | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | `ingest_all` calls `begin_run()` with its per-run resets | REQ-001; AC-1 | Verified: `ingest_all` resets `_routing_results` and `_rolled_back_chunks` at its start; `FileRouter` is built in `RagIngester.__init__`; file is 26691 B (checked in Step 3) | `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `tests/rag/ingestion/test_file_routing.py` | Modify | Add the single-read, reset, damaged-line and failed-append tests | REQ-005, REQ-006; AC-1 to AC-4 | Verified: the file tests the sidecar builder and sidecar content; no test counts journal reads or covers a damaged journal line (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Modify | `journal.jsonl` row in the File Lifecycle table; extend the Retention note | REQ-007; AC-5 | Verified: the table lists three paths and no journal; the Retention note names `registered/` only (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | When the journal is read, what damage means, the retention rule | REQ-007; AC-5 | Verified: the journal paragraph states append-only, non-fatal write failure and no re-attempt of a `moved` entry; nothing on reading, damage or retention (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_ingestion_summary.py` | Journal tests: the already-moved skip, conflict rule and retry idempotency (the mutation evidence); must stay unmodified | REQ-004, REQ-006 |
| `docs/21_rag/rag_01_system_overview.md` | "Retention of `registered/`" states cleanup needs a separate design decision; read, no edit because the decision covers the journal only | REQ-007 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | SHARED-006 gates numeric defaults; confirms no retention number is introduced | REQ-004 |
| `config/ingester.toml` | Has no journal key; no key is added | REQ-004 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-005): a test that calls `route()` twice on one `FileRouter` counts one journal read, the second call honors the entry appended by the first; after `begin_run()` the file is read again and an edited journal is honored.
- `AC-2` (REQ-002, REQ-005): a failed append returns `False`, logs its existing WARNING and does not mark the source moved for later calls.
- `AC-3` (REQ-003, REQ-005): a journal with a truncated line produces exactly one warning per load, the skip still works for the parsed lines, nothing raises.
- `AC-4` (REQ-004, REQ-006): routing decisions are unchanged: the existing journal, conflict and retry tests pass unmodified; the three mutation checks fail as stated.
- `AC-5` (REQ-007): `journal.jsonl` appears in the File Lifecycle table with a stated deletion policy and the manual truncation condition; `rag_02_04` states the read, damage and retention rules; `uv run python tools/run_validation_gates.py` passes.
- `AC-6` (all): `uv run pytest tests/rag/ingestion -q` green; `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `radon cc` of `route` not higher than before; `diff-cover --fail-under=90`.

## Tests
- `REQ-005`: in `tests/rag/ingestion/test_file_routing.py`: `test_journal_is_read_once_per_run_and_appended_entry_is_honored` (count reads of the journal file through a wrapper around `Path.read_bytes`), `test_begin_run_rereads_an_edited_journal`, `test_damaged_journal_line_warns_once_and_routing_continues` (a truncated line plus one valid `moved` entry; one WARNING record per load; the valid source is skipped), `test_failed_journal_append_does_not_mark_the_source_moved` (patch `Path.open` for the journal to raise `OSError`).
- Existing coverage kept: `test_retry_of_journalled_move_is_idempotent`, `test_destination_conflict_keeps_existing_name`, `test_move_failure_marks_pending_and_writes_journal` and the journal field assertions.
- Mutation checks recorded as evidence: remove the `already_moved` skip (an existing test fails); skip the cache refresh after an append; make `begin_run()` a no-op.
- Coverage: `file_routing.py` is measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` (REQ-007): the `journal.jsonl` row and the extended Retention note: never deleted by the pipeline code, no automated retention, manual truncation or archiving is safe only when `chunk/` holds no file that an earlier run reported as moved.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: the journal is read once per run, a damaged line is warned about once per load and skipped, and the retention rule above.
- `docs/21_rag/rag_01_system_overview.md`: no edit (the decision does not cover `rag-src/` as a whole).
- Intent-level wording; no line numbers; no retention number.

## Assumptions
- No numeric retention default is introduced; retention is declared as a manual, condition-guarded operator action (Option B). Whether the owner later wants Option A or an automated policy is theirs to decide with the reappearance scenario answered (UNK-02).
- A journal entry only affects a decision while its source path exists in `chunk/`, so the documented truncation condition (nothing reported as moved is still in `chunk/`) loses no decision at the time of truncation.
- The cache keeps the same decisions as re-reading: it is extended only after a successful append and dropped at each `ingest_all`.
- The journal reader tolerates the additive `sidecar_error` key that the ingestrev009 Plan adds (it reads `status` and `source` only).
- Step 8b overlap judgments: ingestrev009 Plan edits the same `route()` loop (sequenced by the structured dependency); `tests/rag/ingestion/test_file_routing.py` is also a target of the ingestrev009 Plan (different tests: sidecar write failure versus journal reads): compatible; ingestrev001 and ingestrev008 Plans edit the builder in the same file at other statements; ingestrev001 and others edit `ingest_all`'s cache lifetime and docstrings: this Plan adds one call next to the existing resets, compatible; `rag_02_04` is edited by several Plans in different paragraphs: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is a bounded journal an accepted operational requirement, and who owns truncation? | No document assigns ownership | Recommendation recorded and taken: declare the journal an operator-owned bounded record (Option B), with the safe-truncation condition documented; no automated policy and no number | False |
| UNK-02 | Which real scenario is the already-moved skip designed for, given a completed move removes the source from `chunk/`; can a source path reappear? | No document states it; generation-scoped names make a same-name reappearance possible only for an identical-content rebuild or a manual restore | Left open and recorded; it is why Option A (prune) and Option C (filesystem check) are not taken: both could change the outcome for a reappearing path. Owner decision | False |
| UNK-03 | Should a repeated `skipped_conflict` stop appending or become a reported failure? | Documented contract is one line per attempt and a conflict is not a failed move | Left unchanged; recorded as an owner decision (it would change the journal contract or the exit-code rule) | False |
| UNK-04 | Where does the per-run boundary of the cache lie? | `FileRouter` outlives a run | Recommendation recorded and taken: an explicit `begin_run()` called from `ingest_all`; direct `ingest_url_group` callers get one lazy load per router | False |
| UNK-05 | Does a journal write failure need to appear in the run summary? | Not decided; the WARNING exists | Left unchanged; the ingestrev009 Plan keeps summaries and exit code untouched; recorded for the owner | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Modify | Medium: per-run state and journal helper return value | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Low: one call | 4 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_file_routing.py` | Modify | Low: new tests | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Modify | Low: table row | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: five target rows across two source modules, one test module and two docs; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: no import is added; no cycle.
- Consumer scan: `append_journal_entry` is called by `FileRouter._record_attempt` only (its return value is new and used there); `_journal_moved_sources` by `route()` only; `FileRouter.route` by `RagIngester` (four sites) and tests; the journal file by `file_routing.py` and tests only.
- Data ownership: `FileRouter` owns the journal and its in-memory view for a run; `RagIngester` owns the run boundary; the operator owns deletion.
- Error handling: a read `OSError` keeps the empty-set behavior; a write `OSError` keeps its WARNING and now yields `False`; damage is reported once per load; nothing raises into `ingest_url_group`.
- Operational dependency inspection: the file `rag-src/journal.jsonl` is touched only by this module; an operator edit between runs is honored by the reset in `ingest_all`; an edit during a run is not (documented as an operator rule: edit between runs).
- Predictable fallout checks: `route` must not exceed C (14) (the cache lookup replaces the read statement); `vulture` no unused name; module size small; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none.

## Implementation steps
1. **Phase 1: Tests first**
   - [ ] Add the four tests to `tests/rag/ingestion/test_file_routing.py`; run them and record that the single-read, reset and damage tests fail against the current code (REQ-005).
2. **Phase 2: Cache, reset and damage warning**
   - [ ] In `scripts/rag/ingestion/file_routing.py` add the per-run moved-set cache, `begin_run()`, the boolean result of `append_journal_entry` and the once-per-load warning; call `begin_run()` from `ingest_all` in `scripts/rag/ingestion/ingester.py`; run the new tests green and `uv run pytest tests/rag/ingestion -q`; run the three mutation checks (REQ-001, REQ-002, REQ-003, REQ-004, REQ-006).
3. **Phase 3: Documentation**
   - [ ] Update `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` and `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`; read back `docs/21_rag/rag_01_system_overview.md`; run the docs gates (REQ-007).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-6).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Unit with a temporary directory and counting wrappers | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Green; one read, reset, one warning |
| Routing decisions | Existing journal, conflict and retry tests | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_ingester.py -q` | Green, unmodified |
| Readback | Single read site | `rg -n "read_bytes" scripts/rag/ingestion/file_routing.py` | One read site, inside the loader |
| Complexity | `radon` | `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C` | `route` not above C (14) |
| Whole change | Type, lint, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a stale cache changes a decision (a long-lived `RagIngester`, or an operator edit) → **Mitigation**: `begin_run()` at every `ingest_all`; direct `ingest_url_group` callers keep one lazy load per router, which is documented; tests (a) and (b) pin both.
- **Risk**: the cache marks a source moved although the append failed → **Mitigation**: the cache is extended only after a successful append; test (d).
- **Risk**: the documented truncation condition is wrong for a scenario nobody described → **Mitigation**: the condition is conservative (only after `chunk/` holds nothing reported as moved), the reappearance question stays open (UNK-02), and no automated deletion is added.
- **Risk**: ingestrev009 lands late → **Mitigation**: structured dependency; this Plan starts from its final `route()` shape.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests first | Completed | — | 20261218-205320 |  |
| 2 | Cache, reset and damage warning | Completed | — | 20261218-205320 |  |
| 3 | Documentation | Completed | — | 20261218-205320 |  |
| 4 | Verification and deployment hand-off | Completed | — | 20261219-102905 | Verification: 2026-12-18 batch full run (see ingestrev012 step 4 note) and CI green; Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-122025_01_scripts_rag_ingestion_file_routing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-122025_02_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-122025_03_tests_rag_ingestion_test_file_routing.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-122025_04_docs_21_rag_rag_02_01_ingestion_pipeline-overview.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-122025_05_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215054_ingestrev010_moved-source-journal-growth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-181003
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_file_routing.py`, `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (read once per run); confirmed: full read in every route() call | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-2, AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-002 | Derived: cache must be extended only after a successful append to keep decisions identical | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-2, AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Derived from confirmed evidence |
| REQ-003 | Implementation Intent (report damage once per run); confirmed: unparsable lines skipped silently | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-2, AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (routing decisions unchanged; no numeric default) | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-2, AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-001 | Implementation Intent (read once per run); confirmed: full read in every route() call | `scripts/rag/ingestion/ingester.py` | 2 | AC-1 | `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; the already-moved skip is covered by an existing test, the new cases are not | `tests/rag/ingestion/test_file_routing.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (mutation check) | `tests/rag/ingestion/test_file_routing.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |
| REQ-007 | Documentation Impact (File Lifecycle row, retention, read and damage statements) | `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | 3 | AC-5 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact (File Lifecycle row, retention, read and damage statements) | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-122025 -->
