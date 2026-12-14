# The ingestion capacity guard is real code but no production path supplies the tracker it needs

## Priority
Medium

## Summary
`RagIngester` implements the REQ-005 capacity refusal and `config/ingester.toml` declares itself
the RAG capacity owner, but no production caller passes a `RevalidationTracker`, no production
code instantiates the measurement point, and the threshold keys are commented out. The refusal
branch is therefore unreachable in every deployed run: only tests exercise it. Either wire the
guard into the deployed entry point or state in the configuration and documentation that the RAG
store's capacity policy is dormant by design.

## Background
The guard is deliberately structured to refuse at the entry of both write entry points:

- `scripts/rag/ingestion/ingester.py:198-217` — `_capacity_refuses_write(operation, capacity)`
  returns False when `capacity is None` (`:208`) or when the recorded level is not `critical`
  (`:211`); its own docstring states "A tracker that is not supplied, or a store with no recorded
  level, refuses nothing".
- `scripts/rag/ingestion/ingester.py:224-247` — `ingest_all(..., capacity: RevalidationTracker |
  None = None)` refuses the whole batch before opening a connection.
- `scripts/rag/ingestion/ingester.py:296-319` — `ingest_url_group(..., capacity=None)` refuses one
  group and reports it as `STORAGE_FAILED`.

`RAG_STORE_KEY = "rag"` (`ingester.py:41`) is the `rag` key of `db.config.CAPACITY_STORE_PATH_KEYS`,
and `config/ingester.toml` carries the owner comment: "This is the RAG capacity owner file: the
ingester is the RAG write path that can refuse a write at critical."

Verified 2026-12-14, nothing in the deployed path fills those parameters:

- The only production caller of `ingest_all` is `main()` in the same file
  (`ingester.py:614-638`): `ingester.ingest_all(args.force)` at `:634` passes no `capacity`.
  That is the command `deploy/setup_services.sh:296` prints (`python -m rag.ingestion.ingester`).
- `ingest_all` never forwards a tracker to `ingest_url_group`: `_process_url_groups` calls
  `self.ingest_url_group(doc_mgr, db, doc_store, url, paths, force)` (`ingester.py:603`), so the
  per-group guard also always sees `None`.
- `RevalidationTracker.level` (`scripts/shared/capacity_metrics.py:240`) returns a level only after
  `record` (`:210`) has been called. In `scripts/` the only production `record(` call sites are
  `scripts/audit_store/writer_server.py:274` (the audit store) and
  `scripts/db/maintenance.py:774` inside `CapacityCollector.collect` (`:761-780`) - and
  `CapacityCollector` (`scripts/db/maintenance.py:692`) is instantiated only by tests.
- Every capacity threshold key in `config/ingester.toml` is commented out
  ("No value is written: the numeric defaults are unapproved (Needs confirmation, SHARED-006 in
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)"), so even a supplied
  tracker would classify no level: `tests/integration/test_capacity_policy_invariant.py`
  `test_an_unconfigured_store_assigns_no_level_so_no_path_reports_one` asserts exactly that.
- Tests are the only place the guard runs with a level:
  `tests/integration/test_capacity_policy_invariant.py:258` (`ingest_all(capacity=collector.tracker)`),
  `tests/rag/ingestion/test_rag_ingester.py:515,596`, and `tests/rag/ingestion/test_ingestion_summary.py:367`.

`docs/41_db/db_08_active_databases.md:46-47` records both halves: the owner policy, and "critical
refuses the ingestion write at the batch entry (`scripts/rag/ingestion/ingester.py`)" followed by
"This store has no capacity reporting path in the code today". The test module's own header
(`tests/integration/test_capacity_policy_invariant.py:17-21`) states the same: "rag - no reporting
path ... the case asserts the path the plan does assign to this store: its ingestion entry".

## Problem
Three conditions must all hold for the refusal to fire, and none of them holds in a deployed run:
a tracker must be constructed, a level must be recorded for `rag`, and thresholds must be
configured. The code and the owner configuration file both describe an operational guarantee
("refuses a write at critical") that the deployed entry point cannot reach, while the tests that
exercise it construct the tracker, the collector, and the thresholds themselves
(`tests/integration/test_capacity_policy_invariant.py:245-247`). A green capacity-invariant suite
therefore proves the guard honors a level it is handed, not that the RAG write path ever receives
one.

The same class of defect was already found and fixed on another path:
`issues/done/20261012-184834_mcp001_req-006-write-tool-retry-guard-is-structurally-inactive-in-httptransport.call.md`
(a guard whose controlling value was never supplied in production).

## Reason for Change
- A dormant guard is invisible: nothing logs, tests, or documents "the guard did not run", so a
  future operator can reasonably believe `rag.sqlite` writes stop at critical when they do not.
- The owner file `config/ingester.toml` is the place an operator configures capacity; today a
  reader who uncommented `db_size_critical_mb` there would change nothing, because the ingester
  process neither reads those keys nor builds a tracker. `RagIngester.__init__`
  (`ingester.py:163-178`) reads `rag_src_dir`, `embed_url`, `embed_retry`, `embed_workers`,
  `rag_db_path`, `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` - no capacity key.
- `docs/41_db/db_08_active_databases.md:47` states the refusal as behavior of this store, which is
  the operational claim a later review or incident review would rely on.

## Implementation Intent
Decide which of the two states is intended, then make the code, the configuration file, and
`docs/41_db/db_08_active_databases.md` say the same thing:

- Option A (wire it): build the measurement point and thresholds inside the ingester process at
  startup - `CapacityCollector` plus `db.config.build_capacity_thresholds` over the `rag` store -
  and pass the resulting tracker to `ingest_all` in `main()` and onward to `ingest_url_group` in
  `_process_url_groups`. This requires touching `scripts/db/` and the unapproved numeric defaults
  (SHARED-006), so it needs explicit user approval before implementation and a separate decision
  on the threshold values.
- Option B (declare it dormant): keep the guard as an entry-point contract that honors a supplied
  tracker, and state that no production path supplies one: adjust the owner comment in
  `config/ingester.toml` and the `docs/41_db/db_08_active_databases.md:46-47` wording so the
  refusal is described as conditional on a tracker the deployed entry point does not pass, and
  record the decision in the Needs-Confirmation list.

Do not choose by convenience: Option B is correct only if the policy is genuinely "report-only for
rag until the thresholds are approved"; Option A is correct only if the platform intends the RAG
write path to gate itself.

## Target Files or Areas
- `scripts/rag/ingestion/ingester.py` (`main`, `_process_url_groups`, `ingest_all`, `ingest_url_group`)
- `config/ingester.toml` (comment wording; threshold values only under Option A with approval)
- `docs/41_db/db_08_active_databases.md`
- `scripts/db/maintenance.py` and `scripts/db/config.py` (Option A only, cross-boundary)
- `tests/integration/test_capacity_policy_invariant.py` (reference for the current proof shape)

## Required Changes
- State in `RagIngester.ingest_all` and `ingest_url_group` docstrings whether the deployed entry
  point supplies a tracker, so the guard's reachability is readable from the code.
- Under Option A: construct the tracker in `main()`, pass it to `ingest_all`, and forward it in
  `_process_url_groups`; read the threshold keys from `ingester.toml` through the typed config
  instead of hard-coding values.
- Under Option B: reword the owner comment in `config/ingester.toml` and
  `docs/41_db/db_08_active_databases.md:47` so the refusal is described as conditional and the
  absence of a production tracker is recorded as a decision, not an omission.
- Add one test that pins the chosen state: either "the CLI entry point passes a tracker" or "the
  CLI entry point passes none and the guard therefore refuses nothing".

## Constraints
- The refusal reporting shape must not change: `ingest_all` returns the zero-counter summary with
  `VerificationState.UNAVAILABLE` (`ingester.py:247-248`), and `ingest_url_group` reports
  `STORAGE_FAILED` without adding an enum member (`ingester.py:311-315`).
- Do not add a member to `IngestionFailureReason` for capacity; the existing docstring states that
  decision.
- Do not change `shared/capacity_metrics.py` semantics (`classify`, `check_pair_direction`,
  `record`, `level`) and do not invent threshold defaults: the numeric defaults are unapproved
  (SHARED-006) and `issues/20261214-204009_piprev009_sqlite-default-conflict.md` already tracks
  code-default questions.
- Option A crosses into `scripts/db/`; per the import-layer contract in `skills/DESIGN.md` and the
  execution policy, that change requires explicit user approval before implementation.
- `tests/integration/test_capacity_policy_invariant.py` INV-23 must stay green and must not be
  weakened into a self-asserting case.

## Acceptance Criteria
- The code, `config/ingester.toml`, and `docs/41_db/db_08_active_databases.md` describe the same
  reachability for the RAG refusal: reachable in production, or explicitly dormant.
- A test exists that asserts the chosen state of the deployed entry point (`main()` with respect
  to `capacity`), not only the behavior of the guard when handed a tracker.
- `rg "capacity=" scripts/rag` shows either a production call site that passes a tracker, or a
  docstring that states no production caller does.
- `uv run pytest tests/rag/ingestion tests/integration/test_capacity_policy_invariant.py -q` is
  green.

## Testing Expectations
- Add a `main()`-level test (argv patched, ingestion entry spied) that records whether a tracker
  reaches `ingest_all`; this is the assertion that currently does not exist in any form.
- Under Option A, extend the capacity-invariant case so the level reaches the ingestion entry
  through the same production wiring, not through a collector the test builds.
- Mutation check: deleting the `capacity is None` short-circuit (`ingester.py:208`) must fail at
  least one test under Option B (it must not under Option A, where None no longer occurs in
  production); record which outcome was chosen.
- Keep `tests/rag/ingestion/test_rag_ingester.py:515,596` and
  `tests/rag/ingestion/test_ingestion_summary.py:367` refusal assertions intact.

## Documentation Impact
- `docs/41_db/db_08_active_databases.md`: the `rag` capacity bullet must state whether the batch
  entry refusal is reachable from the deployed entry point today.
- `docs/21_rag/rag_05_01-configuration-reference.md`: state that the capacity keys in
  `ingester.toml` are read by no code path until Option A lands, or record that they now are read.
- `docs/21_rag/rag_05_02-execution-guide.md`: only if `main()` gains a capacity step, describe it
  as part of the documented run.
- No new documentation files.

## Out of Scope
- Choosing the numeric capacity thresholds (SHARED-006 is an open decision and is tracked
  separately by `issues/20261214-204009_piprev009_sqlite-default-conflict.md`'s default-value
  discussion).
- Capacity reporting for the read-side RAG health body (`scripts/mcp_servers/rag_pipeline/`), and
  the crawler copy of the capacity keys - crawler review batch.
- The Agent, workflow, mdq, audit, and dedup capacity paths, which already have their own wiring.
- Schema, backup, and retention policy under `scripts/db/`.

## Dependencies
- Requires explicit user approval for any `scripts/db/` or `scripts/shared/` change (Option A).
- Related precedent: `issues/done/20261012-184834_mcp001_req-006-write-tool-retry-guard-is-structurally-inactive-in-httptransport.call.md`.
- Independent of `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md` and the
  freshness issues; the capacity guard sits above the code those issues restructure.

## Unresolved Questions
- 不明: is the RAG capacity policy intended to gate the deployed ingestion run now, or is it
  intentionally dormant until the threshold defaults (SHARED-006) are approved? Not answerable
  from the source or `docs/41_db/db_08_active_databases.md`, which states both the refusal rule and
  the absence of a reporting path.
- 不明: which process is intended to measure `rag.sqlite` - the ingester itself, `db.maintenance`
  run as a scheduled job, or the read-side server - given `CapacityCollector` has no production
  instantiation today.
- 不明: is `ingest_url_group`'s own capacity parameter meant for an external caller (a per-URL
  API), or is it redundant once `ingest_all` gates the batch?

## AI Implementation Instruction
First re-verify the three conditions (no tracker in `main()`, no production `CapacityCollector`,
commented thresholds) before changing anything. Do not invent threshold values and do not modify
`shared/capacity_metrics.py`. Implement only the option the user selects, and add the
entry-point-level test that proves the selected state.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215050
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `config/ingester.toml`, `docs/41_db/db_08_active_databases.md`, `scripts/db/maintenance.py`, `tests/integration/test_capacity_policy_invariant.py`
