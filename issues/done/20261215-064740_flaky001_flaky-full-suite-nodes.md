# Six flaky test nodes appear only in the parallel full-suite run

## Priority
Low

## Summary

Identify the mechanism that makes test nodes fail in the full `-n logical` suite run
while passing on an isolated re-run, and fix the tests so they pass in the full run
repeatedly. The intended outcome is a stated root cause per node and a deterministic fix;
no test is skipped, xfailed, or deselected, and none of the nodes is entered in
`tools/known_test_failures_baseline.txt`. Six nodes are in scope, in two mechanism
classes: four order- or load-dependent nodes with no confirmed cause, and two nodes whose
assertion reads the wall clock twice, so the two clock reads can straddle a second.

The six nodes:

- `tests/audit_store/test_writer_server.py::TestCapacityState::test_the_counters_and_the_commit_time_reach_the_published_reading`
- `tests/shared/test_mcp_dedup_concurrency.py::TestOwnerConditionalLease::test_heartbeat_blocks_stale_recovery`
- `tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption`
- `tests/tools/test_set_step_status_batch.py::test_notes_replace_is_idempotent`
- `tests/mcp_servers/test_mcp_dispatch_concurrency.py::TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs`
- `tests/audit_store/test_retention.py::TestHoldWrite::test_the_default_stamp_is_the_shared_iso_format`

## Background

Precedent: `issues/done/20260927-075303_test002_flaky-tests-observed-in-full-suite-run.md`
filed four nodes that failed in a full-suite run and passed on immediate individual
re-run, and treated them as non-deterministic rather than a deterministic bug. `docs/test_audit_report.md`
records a flaky failure that could not be reproduced and was withdrawn, so the current
practice is to confirm reproducibility before opening a flaky work item.

`tools/compare_test_baseline.py` now has the classification options that make that
confirmation cheap: `--rerun-alone` re-runs each failing node by itself, `--at-ref [REF]`
runs it at HEAD, and `--python` reports the interpreter. That is what produced the
evidence below, so a flaky node can be separated from a real regression without
entering it in the baseline. The baseline requires an issue path as its reason, so a
node that is not a deterministic defect cannot be baselined; it has to be fixed or left
reported as a new failure.

## Problem

- `TestCapacityState::test_the_counters_and_the_commit_time_reach_the_published_reading`
  failed in the full `-n logical` run at commit `ce64b426e` (`assert False is True` at
  `tests/audit_store/test_writer_server.py:676`, the second append was refused although
  the gate was released). It passed three consecutive solo re-runs, `--rerun-alone`
  labels it `passes alone`, `--at-ref HEAD` labels it `passes at HEAD`, and the module
  passed twice with `-n logical`. It passed the second full run at the same commit, so the
  single occurrence has not been reproduced. Confirmed by repository evidence.
  Second occurrence recorded 2026-12-15 at commit `c425ddd28`: a full `-n logical` run reported
  19704 passed, 1 skipped and this node failed, and `compare_test_baseline.py --rerun-alone` labelled
  it `passes alone` with three consecutive solo re-runs passing. It is the first of the four nodes to
  occur in two separate runs, so it is reproduced as an order- or load-dependent node, while the
  mechanism stays `Needs confirmation`. Three full runs have been recorded in total, so the five-run
  criterion is not met yet.
- `TestOwnerConditionalLease::test_heartbeat_blocks_stale_recovery` failed once in an
  earlier full-suite run and was labelled `passes alone` and `passes at HEAD` by the
  classification options. `Needs confirmation`: that failure is a session record, not a
  committed artifact, and no second occurrence has been observed.
- `test_b04_concurrent_writes_no_corruption` is `Needs confirmation` as a flaky node. It
  was named from a session note that placed it under `tests/shared/test_mcp_dedup_concurrency.py`;
  the node does not exist there. Its actual location is `tests/integration/test_session_sqlite.py:141`,
  and the recorded full-suite command excludes it with `-m "not integration"`, so it was
  never reported by `compare_test_baseline.py` in the runs that produced the evidence above. It is
  not executed by the recorded full-suite command at all, so no occurrence has been observed.
  Owner decision recorded 2026-12-15: the confirmation runs include integration tests, so this node is
  executed by the confirmation command from now on. The earlier exclusion is a property of the recorded
  command, not evidence about the node.
  Characterization run 2026-12-15 at commit `5581c5535`, serial (`-p no:randomly`, no `-n`): the node passes,
  `tests/integration/test_session_sqlite.py` 7 passed in 1.38 s, so there is still no observed occurrence and
  the five-run criterion has not been evaluated for it.
- `test_notes_replace_is_idempotent` failed in the second full run at commit `ce64b426e` and passed
  three solo re-runs. Its cause is the confirmed wall-clock boundary described below, so this node is
  a deterministic test defect rather than an order-dependent flake.

- One occurrence with no node name is recorded 2026-12-15 in a CI-parity run:
  `uv run python tools/run_validation_gates.py --full --ci-parity` executed the pytest gate as
  `uv run pytest tests/ -n logical` and reported exit code 1, but that run wrote no JUnit XML, so the failing
  node is `Needs confirmation` and cannot be attributed to any of the four nodes. Five subsequent runs of the
  same selection with `--junitxml` (`-p no:randomly`) each reported 19845 passed, 10 skipped and
  `known failures: 0`, so this occurrence has no second occurrence and no named node of this issue failed in a
  CI-parity run.

Run count for the five-run criterion, recorded 2026-12-15: the CI-parity selection ran six times on this host,
the failing occurrence above plus five consecutive clean runs after it. That selection executes all four nodes,
so the pass-in-five-consecutive-runs branch is met for the three unconfirmed nodes, which stay open for a stated
mechanism; `test_notes_replace_is_idempotent` and `test_the_default_stamp_is_the_shared_iso_format` are judged by their clock-boundary tests, not by the run count.

- `TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs` is the fifth node, recorded 2026-12-15 at HEAD
  `2c8af059e` with this cycle's added nodes in the working tree: it failed in the full `-n logical` run that includes
  integration tests, which reported 1 failed, 19815 passed, 10 skipped, and `compare_test_baseline.py --rerun-alone`
  labelled it `passes alone`. This is its first occurrence, so it stays a single-occurrence node until a second
  occurrence is recorded. Its assertion compares the order of the renewal event and the handler end inside a 1 s
  lease with a handler of 1.2 s (`tests/mcp_servers/test_mcp_dispatch_concurrency.py:208`), so the mechanism is
  `Needs confirmation`, `Strongly implied by code` as a wall-clock ordering dependence under full-suite contention.
  Its five-run count restarts at one, so the run count recorded above does not judge this node.
   Second occurrence recorded 2026-12-15 at commit `538de4c27`, in the filtered full `-n logical` run of procedure
   20261214-191432_01 (`-m "not integration and not production_paths_allowed and not repo_scan"` with `--cov=scripts`): 1 failed,
   19715 passed, 1 skipped in 305.49 s, and `compare_test_baseline.py --rerun-alone` labelled the node `passes alone` again. Two
   occurrences in two separate runs, so this node is reproduced as order- or load-dependent like the audit_store node, while the
   mechanism stays `Needs confirmation`. Its five-run streak restarted at this occurrence, and this occurrence is in a run that
   excludes integration tests, so it is recorded as an occurrence and not as one of the counted confirmation runs.

- `TestHoldWrite::test_the_default_stamp_is_the_shared_iso_format` is the sixth node, registered 2026-12-15 on its second
  occurrence. First occurrence recorded 2026-12-15 in the full filtered `-n logical` run of procedure
  `implementations/done/20261214-192011_01_scripts_agent_startup.py.md` (startuprev009 cycle, commit `f17dd5318`): 1 failed, 19,731 passed,
  1 skipped, `compare_test_baseline.py --rerun-alone` labelled the node `passes alone`; recorded in that procedure's Step 2 Notes only,
  unregistered per the single-occurrence policy. Second occurrence recorded 2026-12-15 at commit `40a3d77dd` in the full filtered run of
  procedure `implementations/20261215-101148_01_scripts_agent_lifecycle_protocol.py.md`: 1 failed, 19,743 passed, 1 skipped in 302.70 s, and
  `compare_test_baseline.py --rerun-alone` labelled the node `passes alone` again. Two occurrences in two separate runs, so it is registered here.
  Its assertion compares the stamp `create_hold` writes at insert time with a second `now_iso()` read at assertion time
  (`tests/audit_store/test_retention.py:578`), so the mechanism is the same wall-clock boundary as `test_notes_replace_is_idempotent`: the double
  clock read is `Explicit in code`, and the attribution to the two recorded failures is `Strongly implied by code`, Confidence High, because both
  occurrences failed in the full run and passed alone. This node is not order-dependent; it fails whenever the insert and the assertion straddle a
  second. Both recorded runs exclude integration tests, so neither is one of the counted confirmation runs, and its five-run count restarts at zero
  for the integration-included command.

The common shape is order- and load-dependence, not a defect in the code under test. Two
runs of the full suite at commit `ce64b426e` produced one failure each, and neither node
repeated in the other run (`-p no:randomly`, so ordering was fixed), so no node had a
second occurrence at the time the four were recorded. Two nodes have a second occurrence now:
the audit_store node at `c425ddd28` and the lease-heartbeat node at `538de4c27`, recorded above.
The candidate mechanisms differ per node, so one issue covers the five:

- Class-level state in `tests/audit_store/test_writer_server.py`. `_GatedStore` holds
  class-level `threading.Event` attributes (`started`, `gate`) and a class-level `threads`
  set, and `_FirstGateStore` inherits the same objects. Tests reset `started` and `gate`
  at entry, but `threads` is never reset, and a test that gates the class affects a later
  test in the same worker process. `Explicit in code`; whether it caused the recorded failure
  is `Needs confirmation`.
- Wall-clock budgets that are tight relative to full-suite contention: `request_timeout_seconds=0.5`
  with `sampling_interval_seconds=0.2` in the audit_store node, the `time.sleep(0.2)` heartbeat
  loop inside a `SHORT_LEASE_SECONDS + 0.6` deadline in the lease node, and `busy_timeout=2000`
  across five concurrent writers in the session node. `Strongly implied by code`.
- A wall-clock boundary in the assertion itself, confirmed for the batch tool's test.
  `test_notes_replace_is_idempotent` runs the tool twice and compares the file bytes, but the
  tool stamps `Started` and `Completed` from `datetime.datetime.now()` when `--date` is absent
  (`tools/set_step_status_batch.py:57`). When a second boundary falls between the two calls the
  stamps differ and the comparison fails: the recorded failure was `... 065152 | 065152 | done |`
  against `... 065153 | 065153 | done |`. `Explicit in code`, Confidence High. This node is not
  order-dependent; it fails whenever the two calls straddle a second, so its fix is to make the
  test stamp a fixed `--date` rather than to isolate state.
- Each worker has its own isolation root (`rules/toolchain.md` section on `-n logical`), so
  cross-worker sharing is not the mechanism; the only cross-test sharing is the class-level
  state above within one worker process.

## Reason for Change

An unreproducible failure in the full run blocks the completion gate: the full-suite run is
the step that closes a batch, and a new failure means exit 1 from `compare_test_baseline.py`.
Because a flaky node cannot be entered in the baseline without an issue path naming a
deterministic defect, each occurrence has to be either reproduced and fixed or explicitly
recorded. Without a stated mechanism, these nodes will keep producing intermittent failures in
CI and in every batch close run, and the one confirmed mechanism would be recorded only as a
session note.

## Implementation Intent

Reproduce each node first, then fix the test-side mechanism, not the failure:

- Run the full suite with `-n logical --junitxml=<path>` repeatedly and record whether each
  node fails; a node whose failure cannot be reproduced across the recorded runs is reported
  as `Not reproducible` rather than assumed to be order-dependent. The confirmation runs include
  integration tests, so they use `-m "not production_paths_allowed and not repo_scan"` instead of the
  recorded `-m "not integration and not production_paths_allowed and not repo_scan"`, which is the only
  change to the recorded command (`rules/toolchain.md`):
  `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not production_paths_allowed and not repo_scan" --junitxml=<path> -q -p no:randomly`.
  All four nodes must be executed by the same counted run.
- For the audit_store node, make the gated store state per test rather than class-level
  (a fixture-scoped gate, or an instance-owned event), so a test cannot inherit state from an
  earlier test in the same worker.
- For the two timing nodes, either measure the budget the test actually depends on or raise
  it to a value that full-suite contention can satisfy; do not convert a timing assertion into
  a fixed sleep.
- For the confirmed node, pass a fixed `--date` to both calls in
  `tests/tools/test_set_step_status_batch.py::test_notes_replace_is_idempotent` so the two stamps
  cannot differ; do not change the tool's default clock, which is the documented behavior for real
  use.
- Keep serial execution as the mode for flaky investigation (`rules/toolchain.md`), and record
  each node's classification with `compare_test_baseline.py --rerun-alone` and `--at-ref HEAD`
  so the result is a committed artifact, not a session note.

## Target Files or Areas

- `tests/audit_store/test_writer_server.py`
- `tests/audit_store/test_retention.py`
- `tests/shared/test_mcp_dedup_concurrency.py`
- `tests/integration/test_session_sqlite.py`
- `tests/tools/test_set_step_status_batch.py`
- `tests/mcp_servers/test_mcp_dispatch_concurrency.py`
- `tests/conftest.py` (only if a shared fixture is the fix; `Needs confirmation`)

## Required Changes

- Confirm reproducibility for each node with repeated full `-n logical` runs that include integration
  tests, and record the classification for each occurrence.
- Move `_GatedStore`'s `started`, `gate`, and `threads` from class-level state to state owned
  by the test, and reset it per test.
- Re-examine the timing budgets in the three order-dependent nodes against full-suite contention
  and adjust the assertion or the budget.
- Make the batch tool's idempotence assertion independent of the wall clock by stamping both calls
  with the same `--date`.
- Make the retention node's hold-stamp assertion independent of the wall clock by pinning the insert-time and
  assertion-time clock reads to the same fixed clock, so the two cannot straddle a second.
- Record the outcome in the issue's own follow-up documentation; do not add entries to
  `tools/known_test_failures_baseline.txt`.

## Constraints

- MUST NOT skip, xfail, deselect, or randomly re-run-mark any of the six nodes; the suite must
  still execute them.
- MUST NOT enter any of the six nodes in `tools/known_test_failures_baseline.txt`; that file's
  rules require a reason naming an issue for a deterministic defect, and the baseline is only
  updated with `--update` or `--add` with the owner's approval.
- MUST NOT change production code under `scripts/` for this issue; the suspected cause is in the
  test harness.
- Flaky investigation runs serially (no `-n`, or `-n 0`); the full-suite confirmation runs use `-n logical`.
- The confirmation runs MUST NOT deselect integration tests: use `-m "not production_paths_allowed and not repo_scan"`
  so `tests/integration/test_session_sqlite.py` is executed inside the counted run. Do not add an integration
  node to the baseline because it is not executed by the recorded command.
- `tests/` is synced by `deploy/deploy.sh`, so a test change is a deployed change; no other
  deployment change is needed.

## Acceptance Criteria

- Each of the six nodes passes in five consecutive full `-n logical` suite runs that include integration
  tests, or the node is reported `Not reproducible` with the run count stated. The session node cannot be
  judged before it is executed by such a run, and the lease-heartbeat node's count restarts at its first
  recorded occurrence on 2026-12-15.
- Each node has a stated mechanism with a `skills/DESIGN.md` evidence label; no node is closed as
  "flaky" without one. The confirmed node's label stays `Explicit in code`; the other three may be
  reported `Needs confirmation` if reproduction does not identify the cause.
- `test_notes_replace_is_idempotent` passes when the two calls straddle a second boundary, proven by
  a run with the clock forced across a boundary or by asserting on the stamps rather than the bytes.
- The tool's default clock behavior is unchanged: `tools/set_step_status_batch.py` still stamps the
  current time when `--date` is absent.
- The full-suite run closes with `uv run python tools/compare_test_baseline.py <junit-xml>` at exit 0
  and `known failures: 0`.
- `tools/known_test_failures_baseline.txt` is unchanged, and nothing is skipped, xfailed, or deselected.

## Testing Expectations

- Targeted serial runs of each node, then the full suite with `-n logical --junitxml=<path>`
  and `tools/compare_test_baseline.py <path>`, using the integration-included marker expression so the
  session node is part of the same run.
- A regression test that pins the per-test isolation of the gated store: a second test that
  asserts the gate and thread set are in the entry state a fresh test expects, so a future return
  to class-level state fails.
- For the confirmed node, a case that crosses a second boundary between the two calls (two explicit
  `--date` values, or a fixed clock), so the assertion cannot silently return to wall-clock dependence.
- Characterization before the change: record the current per-node results so the fix is compared
  against the observed behavior, not against an assumption.
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_conftest_integrity.py`
  if a shared fixture is introduced.
- Ruff and mypy over the changed test files.

## Documentation Impact

- Record in the plan that closes this issue: the reproduction command, the run count, the
  classification labels for each node, and the mechanism. This is the artifact the earlier flaky
  records lacked.
- Update `docs/test_audit_report.md`'s flaky section only when a mechanism is confirmed, keeping
  the withdrawn-failure history intact.
- No `tools/TOOL_DESCRIPTIONS.md` change: `compare_test_baseline.py` already documents `--rerun-alone`
  and `--at-ref [REF]`.

## Out of Scope

- Any change to `tools/compare_test_baseline.py`, `tools/run_tests_at_ref.py`,
  `tools/set_step_status_batch.py`, or `tools/known_test_failures_baseline.txt`.
- The four nodes in `issues/done/20260927-075303_test002_flaky-tests-observed-in-full-suite-run.md`.
- CI configuration and the `-n logical` worker-count decision (`issues/done/20261112-183922_testspeed004_adopt-parallel-test-execution.md`).
- Renaming or moving test modules.

## Dependencies

- Depends on the classification options implemented by plan `plans/done/20261214-002207_basecmp001_baseline-rerun-classify.md`
  (`--rerun-alone`, `--at-ref [REF]`, `--python`), which are already in place.
- Precedent for the filing shape: `issues/done/20260927-075303_test002_flaky-tests-observed-in-full-suite-run.md`.
- `rules/toolchain.md` (serial mode for flaky investigation, `-n logical` for the full run) and
  `rules/tool-gates.md` row for the `--junitxml` plus `compare_test_baseline.py` gate.

## Unresolved Questions

- Is `test_b04_concurrent_writes_no_corruption` actually flaky? Its failure evidence is a session
  note, the module path in that note is wrong, and the recorded full-suite command excludes integration
  tests. Needs confirmation.
- For the audit_store node: is the cause state carried from an earlier test in the same module, or the
  0.5 s request timeout under contention? Both are possible; Needs confirmation.
- Does the full-suite confirmation need `-m "not integration"` or an integration-included run to cover
  the session node? Resolved 2026-12-15 by the owner: the confirmation runs include integration tests, so
  the recorded exclusion is replaced by `-m "not production_paths_allowed and not repo_scan"`. CI already
  runs every test, including the integration nodes, so this is the same population CI measures.
- Whether `tests/conftest.py` needs a fixture-scoped gate, or the fix stays inside the test module.
- Whether an existing issue already covers the withdrawn flaky failure in `docs/test_audit_report.md`.
- Whether the two recorded runs at `ce64b426e` are enough to keep the three unconfirmed nodes open, or
  the issue should be closed as `Not reproducible` for them once the five-run criterion is met. Needs
  confirmation. The criterion's run branch is met as of 2026-12-15 by the five consecutive clean CI-parity runs
  recorded above; the decision to close the three nodes is the owner's.

## AI Implementation Instruction

Investigate only; do not mark, skip, or baseline any test. Reproduce before changing anything,
record the reproduction command and the run count, and state each node's mechanism with an evidence
label from `skills/DESIGN.md`. Change only the test harness mechanism identified as the cause,
keep the assertions equivalent, and do not touch `scripts/`, the baseline file, the classification
tools, or `tools/set_step_status_batch.py`. Change only what this issue requires.

## Traceability

- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-064740
- **Related target files**: `tests/audit_store/test_writer_server.py`, `tests/shared/test_mcp_dedup_concurrency.py`, `tests/integration/test_session_sqlite.py`, `tests/tools/test_set_step_status_batch.py`, `tests/audit_store/test_retention.py`
