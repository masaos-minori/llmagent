## Goal
- Cut the measured wall time of `tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain` from 61.30 s to about 12 s by making the connection stand-in simulate the long search statement only, and pin the drain-pending condition it exists to model, so the reduction cannot silently remove the contract.

## Priority
Low

## Scope
- **In-Scope**: the `RecordingConnection.execute` polling simulation in `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` (PRAGMA setup statements exempted); the target node's poll count (literal `1200` replaced by a constant derived from `DRAIN_INTERVAL_SEC` and `POLL_INTERVAL_SEC`); a pinned guard that the worker is still pending when the drain expires; the suite timing statement in `rules/toolchain.md` section 6.
- **Out-of-Scope**: `scripts/mcp_servers/mdq/search.py` and `DRAIN_INTERVAL_SEC` (the Issue's Constraint forbids changing the drain constant, and measurement shows it is not the cost driver); `scripts/db/helper.py`; the `benchmark` rows in `tests/mcp_servers/mdq/test_mdq_benchmark.py`; production cancellation behaviour; every other mdq test module.
- **Dependencies**: `N/A: none`. The plan that filed this Issue is a title reference only — its `plans/done/` document records the measurement this Plan builds on and implements none of it.
  - **Depends on**: none.

## Background
`rules/toolchain.md` section 6 records the five slowest tests, and this node is first in that
list (60.61 s at `6004242a7` with the section 7 coverage command plus `--durations=25`). The
Issue records 60.94 s in a suite run at `b8f2ccf25` and 60.80 s for the node alone at
`2722c6160`, and states that only about a quarter of the time is explained by the stand-in's
single-statement polling floor (`POLL_INTERVAL_SEC` 0.01 s at
`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:48`, `scope.polls = 1200` at `:244`, plus
the 5.0 s `DRAIN_INTERVAL_SEC` at `scripts/mcp_servers/mdq/search.py:53`). This plan is the
follow-up that `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md` filed for that
node (its REQ-007 recorded the three timing follow-ups and implemented none of them).

## Problem
Measured at HEAD `43f827d89` with `uv run pytest "<node>" -p no:randomly --durations=10 -q`:
1 passed, exit 0, 61.30 s call / 0.39 s setup / 0.01 s teardown (61.86 s total). The statement
trace shows why: the measured flow runs **five** stand-in `execute()` calls on one connection,
each 12.24 s (1200 polls x 0.01 s), starting at +0.00, +12.24, +24.47, +36.71 and +48.96 s,
ending at +61.21 s. Three of the five (36.7 s of the 61.21 s) are not search statements at all:
`PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL` and `PRAGMA busy_timeout=5000`, applied by
`apply_connection_pragmas` (`scripts/db/helper.py:49-52`) through `SQLiteHelper.open()`
(`scripts/mcp_servers/mdq/search.py:351-357`). The Issue's unattributed 48.8 s is therefore four
additional stand-in statements, not an unexplained wait. The contract-mandated wait the test
asserts is only 5.05 s (the 0.05 s fixture timeout at
`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:144` plus the 5.0 s drain).

## Reason for Change
Three quarters of the node's cost is stand-in polling applied to connection setup, which is test
construction overhead rather than the contract the module is marked `contract` for
(`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:46`). The overhead is now attributable, so
it can be removed without touching the assertion, and `rules/toolchain.md`'s recorded timing can
then carry a value that reflects what the test actually has to wait for.

## Implementation Intent
Exempt the connection-setup statements from the polling simulation, so the stand-in simulates only
the statements the contract is about; replace the magic poll count with a named constant derived
from the production drain interval; and pin the condition the poll count exists to create (the
worker still pending when the bounded drain expires) through the cancellation record the search
path already emits, so a future edit that lowers the poll count below the usable floor fails the
test instead of passing a weakened version of it. Re-measure the suite timing statement afterwards.

## Requirements
- `REQ-001`: `RecordingConnection.execute` (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:78-85`)
  skips the polling simulation for connection-setup `PRAGMA` statements and keeps it for every
  other statement, so a `PRAGMA` runs on the real connection with no simulated sleep.
- `REQ-002`: the target node's poll count comes from a module-level constant named for what it
  guarantees, valued `int((DRAIN_INTERVAL_SEC + 1.0) / POLL_INTERVAL_SEC)` = 600 (6.00 s per
  simulated search statement, 12.00 s across the two measured search statements), replacing the
  literal `1200` at `tests/mcp_servers/mdq/test_mdq_search_cancellation.py:244`; every other node
  keeps its own `scope.polls` value.
- `REQ-003`: the target node pins the drain-pending condition independently of the poll count: it
  asserts the cancellation record the search path emits carries `worker_stopped=False`
  (`scripts/mcp_servers/mdq/search.py:236-245`), and it asserts that the simulated statement
  duration it configured exceeds `DRAIN_INTERVAL_SEC` by the margin `REQ-002` names.
- `REQ-004`: nothing is weakened: the timing window `drain - 0.5 <= waited <= drain + 1.0`
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:257`), the `assert 0 < drain <= 10.0`
  bound (`:241`), the `not interrupted` assertion (`:258`), the no-raw-query-text assertion
  (`:230-231` style, kept for this node's own outcome), the module's `contract` marker and its
  requirement citation stay as they are.
- `REQ-005`: no production file changes: `scripts/mcp_servers/mdq/search.py` keeps
  `DRAIN_INTERVAL_SEC = 5.0` and `scripts/db/helper.py` keeps its pragma list; the diff is confined
  to the two `Implementation Target Files` rows.
- `REQ-006`: `rules/toolchain.md` section 6's five-slowest-tests statement records the
  re-measured value for this node in the same command form the statement already names, and the
  list is re-sorted to the measured order.
- `REQ-007`: all eight nodes of `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` stay green
  ordered and shuffled, `tests/mcp_servers/mdq/` stays green, and no failure appears outside
  `tools/known_test_failures_baseline.txt`.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Modify | exempt `PRAGMA` setup statements from the stand-in's polling simulation, replace the literal `1200` with the derived poll constant, and pin the drain-pending condition through the cancellation record and the poll-margin assertion | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`, `AC-1`, `AC-2`, `AC-3`, `AC-4`, `AC-6` | statement trace at `43f827d89`: five `execute()` calls on one connection, 12.24 s each, of which `PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL` and `PRAGMA busy_timeout=5000` are connection setup from `scripts/db/helper.py:49-52`; emulated edit (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py` re-measured through a read-only pytest plugin) → node 12.26 s, module 8 passed in 13.71 s against the 61.30 s / 68.50 s baseline; re-measured at `336e2ab77` during procedure generation (same read-only plugin): node 61.35 s baseline, 25.16 s with the `PRAGMA` exemption alone, 31.26 s with polls 600 alone, 12.34 s with both, module 8 passed in 13.48 s (checked in Step 3) | `itself` | Verified |
| `rules/toolchain.md` | Modify | refresh the section 6 five-slowest-tests timing statement with the re-measured value for this node and the re-sorted list | `REQ-006`, `AC-5` | `rules/toolchain.md` section 6 names this node first at 60.61 s measured at `6004242a7` (`:133`); `rg -n "toolchain\.md" tests/` finds three prose references and no assertion on the recorded list; the file has changed since the Plan was filed (`e7c1a284e` rewrote the section 6 `repo_scan` paragraph and the section 7 coverage paragraph and the section 1 entry-point text) while leaving the five-slowest sentence and the section 7 command block this row re-measures untouched (checked in Step 3) | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Verified |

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
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/search.py` | `DRAIN_INTERVAL_SEC` (`:53`), `_await_with_bounded_drain` (`:206-247`) and the `code=timeout outcome=cancellation ... worker_stopped=` record (`:236-245`) that `REQ-003` pins; read-only, never modified | `REQ-002`, `REQ-003`, `REQ-005` |
| `scripts/mcp_servers/mdq/mdq_service.py` | the search timeout the fixture patches (`search_timeout_sec`, config `search_timeout_sec = 30` in `config/mdq_mcp_server.toml:92-95`) that sets the 0.05 s test value | `REQ-002` |
| `scripts/db/helper.py` | `apply_connection_pragmas` (`:37-52`) is the source of the three `PRAGMA` statements the stand-in today simulates, and `interrupt_when` (`:188-200`, `check_every=1000`) is the progress-handler contract the stand-in models | `REQ-001`, `REQ-005` |
| `scripts/shared/formatters.py` | `fmt_kvlog` (`:50-56`) renders the pinned record; a bool renders as Python text, measured `worker_stopped=False` | `REQ-003` |
| `tests/mcp_servers/mdq/_startup.py` | the fixture's `make_startup` path, which fixes the config values the node runs under | `REQ-002` |
| `config/mdq_mcp_server.toml` | `search_timeout_sec = 30` (`:92-95`) is the production value the fixture overrides | `REQ-002` |
| `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md` | records the 60.94 s suite entry, the 60.80 s node measurement, and the follow-up filing this Plan answers; implements none of it | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `uv run pytest "tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain" -p no:randomly --durations=1 -q` reports a call time of at most 15 s, against the measured 61.30 s at `43f827d89`.
- `AC-2` (`REQ-002`): `rg -n "1200" tests/mcp_servers/mdq/test_mdq_search_cancellation.py` reports no poll-count literal, and the named constant resolves to 600 at the current `DRAIN_INTERVAL_SEC` and `POLL_INTERVAL_SEC`.
- `AC-3` (`REQ-003`): the node passes while asserting `worker_stopped=False` on the cancellation record, and lowering the poll constant fails the node through one of the two guards: at HEAD `336e2ab77` polls 450 (9.84 s) and 300 (6.78 s) still pass the timing window, so the margin assertion `REQ-003` names is what fails any value below the derived 600, while at polls 100 the drain itself succeeds and the node reports `worker_stopped=True` and fails `assert drain - 0.5 <= waited <= drain + 1.0` with `waited = 2.04`.
- `AC-4` (`REQ-004`): the diff of `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` changes no existing assertion bound, keeps the `pytestmark = pytest.mark.contract` line and the requirement citation in the module docstring, and keeps every other node's own `scope.polls` value.
- `AC-5` (`REQ-005`, `REQ-006`): `git diff --name-only` names only the two target rows; `rg -n "DRAIN_INTERVAL_SEC = " scripts/mcp_servers/mdq/search.py` still reports `5.0`; `rules/toolchain.md` section 6 names this node with the new measured value and stays under its ceiling (15512 B against a 20480 B ceiling, headroom 4968 B at `336e2ab77`; 14561 B and headroom 5919 B at `43f827d89`) with `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` passing.
- `AC-6` (`REQ-007`): `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` reports 8 passed (predicted module total 13-15 s against the measured 68.50 s), `uv run pytest tests/mcp_servers/mdq -n logical -q` is green, and `uv run python tools/run_validation_gates.py` exits 0.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-007`: the existing eight-node module is the test
  (the Issue's Testing Expectations state no new test is added). Run it ordered
  (`-p no:randomly`) and shuffled, and run the whole `tests/mcp_servers/mdq/` directory.
- `REQ-003`: the floor guard is verified by a deliberate temporary lowering of the poll constant
  below the derived value, expecting the node to fail, then restoring it: the margin assertion fails
  for any value below 600, and at a deep lowering the drain itself succeeds and the `worker_stopped`
  pin reports `True`. The read-only probe recorded both states at `336e2ab77` (polls 100:
  `worker_stopped=True`, `waited = 2.04`; polls 300 passes at 6.78 s, polls 450 at 9.84 s, polls 600
  at 12.34 s).
- `REQ-006`: one full-suite run with the `rules/toolchain.md` section 7 coverage command plus
  `--durations=25`, recorded with its exit code, and `uv run python tools/compare_test_baseline.py`
  for the failure comparison.

## Documentation Impact
No `docs/*.md` update: no document under `docs/` records suite timings (verified by
`rg -rln "test_caller_waits_for_the_worker_inside_the_bounded_drain" docs/`, which reports no
match), which is what the Issue's `Documentation Impact` states. The timing record the Issue names
lives in `rules/toolchain.md` section 6, which is row 2 of `Implementation Target Files`
(`REQ-006`).

## Assumptions
- A connection-setup `PRAGMA` statement is not "a statement long enough for the handler to be
  consulted" that the module docstring models
  (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:18-20`), so exempting it from the
  polling simulation changes what is simulated, not what is asserted.
- A `time.sleep`-based simulation never finishes early, so the worker's pending state at the drain
  deadline is monotone in the poll count: raising the count cannot make the drain succeed, and the
  only failure direction is lowering it below the floor.
- `fmt_kvlog` renders a bool as its Python text, so the pinned substring is `worker_stopped=False`
  (measured log line at `43f827d89`).
- The 60.61 s, 60.80 s and 61.30 s values recorded at three revisions are the same mechanism under
  different measurement commands and hosts, not different behaviours.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether 600 polls (6.00 s per simulated statement, 12.34 s node) is the right margin for this host under `-n logical --cov`, or whether 450 polls (9.84 s) is enough once the `worker_stopped` pin exists | No measurement of repeated runs under full-suite load; the single-node emulations measure 12.34 s, 9.84 s and 6.78 s for polls 600, 450 and 300 at `336e2ab77` (12.26 s, 9.28 s and 6.22 s at `43f827d89`) | Recommended: keep 600 in this Plan; the owner may lower it to 450 after two consecutive green full-suite runs report no flake on this node | False |
| UNK-02 | Whether the node stays inside the recorded five-slowest list after the reduction | No post-change full-suite `--durations=25` measurement exists; the predicted order is `tests/mcp_servers/mdq/test_mdq_benchmark.py::test_index[concurrency-32]` 38.72 s, this node 12-15 s, then the 9.70 s, 8.04 s and 6.34 s entries already listed in `rules/toolchain.md` section 6 | Resolved by the Phase 2 re-measurement, which writes the measured order into row 2 instead of the prediction | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Modify | Low: a test stand-in and one node's parameters; `rg` over `tests/`, `scripts/` and `tools/` finds no importer of this module, and `set_progress_handler` appears in no other test file (Step 3) | N/A | N/A | not applicable (rsynced) |
| `rules/toolchain.md` | Modify | Low: one recorded measurement line in a covered instruction file; the section 6 command sequence itself is unchanged | N/A | N/A | not applicable (rsynced) |

## Design
Path A: Step 3's direct verification covered the target file and its immediate dependencies, and
Step 5's validation quality baseline is `N/A: no Python target` — neither target row is a Python
file under `scripts/` or `tools/` (row 1 is under `tests/`, row 2 is under `rules/`), so `radon`,
`vulture` and `bandit` were not run, and the diff-cover baseline is `N/A: no changed lines before
implementation`.

- Attribution (the Issue's first Required Change). The single-node measurement at `43f827d89` is
  recorded in `Problem` above: 61.30 s call / 0.39 s setup / 0.01 s teardown, 1 passed, exit 0, with
  the Issue's own command (`uv run pytest "<node>" -p no:randomly --durations=10 -q`), against the
  Issue's 60.80 s at `2722c6160` and `rules/toolchain.md`'s 60.61 s at `6004242a7`. The statement
  trace attributes the whole call time: five stand-in statements, 12.24 s each, span 48.96 s
  between first and last start, last statement ending at +61.21 s. Three are `PRAGMA` setup
  (36.7 s), two are the search statements (24.5 s). The drain interval itself contributes 5.05 s of
  the asserted wait, not of the wall cost.
- Contract decision (correction to the Issue's Implementation Intent). Lowering `scope.polls` or
  `POLL_INTERVAL_SEC` alone cannot reach the controllable part, because 36.7 s of the 61.21 s is the
  same polling applied to connection setup. `REQ-001` adds the third lever the Issue did not name.
  `POLL_INTERVAL_SEC` is kept at 0.01 s: it models the handler cadence SQLite uses every
  `check_every` VM steps (`scripts/db/helper.py:188-200`), so changing it changes what the stand-in
  models, while the poll count only changes how long the statement is.
- Floor and pin. `REQ-002` derives 600 polls from the production constant so that a single
  simulated search statement (6.00 s) outlives the drain deadline (0.05 s timeout + 5.0 s drain =
  5.05 s) with about 1 s of margin, without assuming how many statements the flow runs. `REQ-003`
  adds the semantic pin the poll count alone cannot give: at polls 300 and 450 the node passes
  today's assertion set, but at polls 100 the drain succeeds and the record reads
  `worker_stopped=True`. Pinning `worker_stopped=False` makes the loss of the condition a test
  failure rather than a quiet pass, which is what the Issue's Constraint against weakening the
  assertion asks for.
- Measured effect of the edit, obtained through a read-only pytest plugin under `/tmp/opencode`
  that re-implemented the stand-in's loop over `sqlite3.Connection.execute` without modifying any
  repository file: node 12.26 s and module 8 passed in 13.71 s at polls 600; 14.29 s and 15.52 s at
  polls 700; 9.28 s at polls 450; 6.22 s at polls 300; failing at polls 100. Baselines on the same
  host and date: node 61.30 s, module 8 passed in 68.50 s. The other seven nodes also drop (for
  example `test_repeated_timeouts_do_not_leak_connections` 2.77 s to 0.17 s), because they too paid
  the `PRAGMA` polling overhead with their own 30-poll counts.
- Re-verification at procedure-generation time (`336e2ab77`, same read-only plugin under
  `/tmp/opencode`, no repository file modified): node 61.35 s baseline, 25.16 s at polls 1200 with
  the `PRAGMA` exemption alone (36.2 s attributed to connection setup, against the 36.7 s of the
  `43f827d89` trace), 31.26 s at polls 600 with `PRAGMA` polling kept, 12.34 s with both edits,
  module 8 passed in 13.48 s; polls 450 (9.84 s) and polls 300 (6.78 s) pass, polls 100 fails with
  `worker_stopped=True` and `waited = 2.04`. Every `path:LINE` citation still resolves at this
  revision (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:46,48,78-85,241,244,257,258`;
  `scripts/mcp_servers/mdq/search.py:53,206-247,236-245`; `scripts/db/helper.py:37-52,188-200`;
  `scripts/shared/formatters.py:50-56`; `config/mdq_mcp_server.toml:92-95`). The captured record
  line confirms `REQ-003` is assertable through `caplog`:
  `op=mdq_search query=<hash> code=timeout outcome=cancellation timeout_sec=0.05
  drain_interval_sec=5.0 worker_stopped=False`.
- Two Plan corrections found by that re-verification. (1) Row 1's `Related Tests` cell now reads
  `itself`: naming the row's own path made `tools/check_plan_target_rows.py` report it as a
  companion of itself (`companion: seq 1 ... <- row 1`, `documents to generate: 1`), the quirk the
  open issue `issues/20261213-170618_rowself001_target-rows-self-reference.md` tracks; this row has
  no code row to accompany, so it stays a standalone row with its own procedure document. (2) `AC-3`
  and the `Tests` section now name which guard fails at which poll count, because polls 450 and 300
  pass the timing window: a lowering below the derived 600 is caught by the margin assertion, not by
  the timing window, and only the `worker_stopped` pin catches the drain succeeding.
- Plan-level overlap check (`tools/check_plan_target_overlaps.py`): `rules/toolchain.md` is targeted
  by this Plan and by `plans/20261213-170138_mypyhook001_measure-the-mypy-hook.md`. Not a conflict:
  that Plan writes mypy timings into section 2 and registers `NC-022` in `docs/00_governance/`, this
  row rewrites the section 6 five-slowest-tests sentence; the two edits touch disjoint sections. The
  commit `e7c1a284e` already applied to that file rewrote the section 1 entry point, the section 6
  `repo_scan` paragraph and the section 7 coverage paragraph, and left both the five-slowest sentence
  (`:133`) and the section 7 command block this Plan re-measures unchanged.
- Predictable fallout check (`skills/issue-to-plan/workflow-edge.md` Step 3). Module size: `not
  affected`, no `scripts/` or `tools/` file gains code. Skill size: `rules/toolchain.md` is a
  covered instruction file that gains text — 15512 B against a 20480 B ceiling, headroom 4968 B at
  `336e2ab77` (14561 B and headroom 5919 B at `43f827d89`; `uv run python tools/check_skill_size.py
  --headroom rules/toolchain.md`), and the refresh
  replaces one measured value and one ordering in an existing sentence, so no edge file needs a
  row. Pinned counts: `rg -n "toolchain\.md" tests/` finds three prose references
  (`tests/audit_store/test_writer_server.py:1131`, `tests/tools/test_compute_procedure_test_counts.py:85`,
  `tests/tools/test_run_validation_gates.py:968`) and no assertion on the recorded timings, so no
  count-pinning test becomes a row; `rg -n "POLL_INTERVAL_SEC|scope.polls|DRAIN_INTERVAL_SEC" tests/`
  finds no other test reading this module's stand-in constants. Tool inventory: `not affected`, no
  `tools/` file is added or removed. Generated blocks: `not affected`, `rules/` is not a
  generated-reference domain.
- Not affected. `scripts/mcp_servers/mdq/` production code, `scripts/db/helper.py`,
  `scripts/shared/formatters.py`, `config/mdq_mcp_server.toml` and the other mdq test modules keep
  their current content (`REQ-005`). The other seven nodes of the target module keep their own poll
  counts and their own assertions. No deploy step: the diff touches no `scripts/` or `config/`
  file, so `deploy/deploy.sh` needs no copy-line change (`not applicable (rsynced)` in
  `Affected areas`).
- Closed question from the Issue's `Unresolved Questions`. The question "how many stand-in
  `execute()` calls does the measured flow run" is answered: five, of which three are `PRAGMA`
  setup. The module docstring's fail-first note (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:9-13`,
  dated 20261128) stays as historical text: all eight nodes pass at `43f827d89`.

## Implementation steps
1. **Phase 1: stand-in edit (row 1)**
   - [ ] Skip the polling simulation for connection-setup `PRAGMA` statements in
      `RecordingConnection.execute`, keeping the handler-polling loop for every other statement
      (`REQ-001`; `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`)
   - [ ] Replace the literal `1200` in the bounded-drain node with the named constant derived from
      `DRAIN_INTERVAL_SEC` and `POLL_INTERVAL_SEC`, and leave the other nodes' poll counts as they
      are (`REQ-002`; `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`)
   - [ ] Add the two guards that pin the drained-but-not-stopped condition: the `worker_stopped=False`
      assertion on the emitted cancellation record and the poll-margin assertion (`REQ-003`,
      `REQ-004`; `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`)
   - [ ] Re-measure the node and the module with the recorded commands and record the values with
      their exit codes (`REQ-001`, `REQ-002`, `REQ-007`;
      `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`)
   - [ ] Verify the floor guard by temporarily lowering the poll constant below the derived value,
      confirming the node fails on the `worker_stopped` pin, and restoring it (`REQ-003`;
      `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`)
2. **Phase 2: suite re-measurement and timing statement (row 2)**
   - [ ] Run the `rules/toolchain.md` section 7 coverage command once with `--durations=25` added,
      and record the five slowest entries with the run's exit code (`REQ-006`, `REQ-007`;
      `rules/toolchain.md`)
   - [ ] Rewrite the section 6 five-slowest-tests sentence with the measured value for this node and
      the measured ordering, keeping the existing command and host attribution (`REQ-006`;
      `rules/toolchain.md`)
3. **Phase 3: verification (no target row)**
   - [ ] Run `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` ordered and
      shuffled, `uv run pytest tests/mcp_servers/mdq -n logical -m "not repo_scan" -q`, the static
      gates for the changed files, and `uv run python tools/compare_test_baseline.py`
      (`REQ-007`; `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`, `rules/toolchain.md`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and `uv run python
      tools/check_skill_size.py --headroom `rules/toolchain.md`` (`REQ-006`, `REQ-007`;
      `rules/toolchain.md`)

No deploy step: the Plan changes no `scripts/` or `config/` file, so there is nothing for
`deploy/deploy.sh` or `deploy/build_binaries.sh` to deliver (`Affected areas` records
`not applicable (rsynced)` for both rows).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Integration (the module's own eight nodes) | `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q --durations=8` | 8 passed, exit 0; this node at most 15 s against the measured 61.30 s; module total 13-15 s against the measured 68.50 s |
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Regression, ordered and shuffled | `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -p no:randomly -q` then the same command without `-p no:randomly` | 8 passed both ways, exit 0 (`pytest-randomly` is installed, `pyproject.toml:64`) |
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Negative check for the floor guard | temporarily lower the poll constant, run the node, restore the constant | the node fails: the margin assertion catches any value below 600 (polls 450 and 300 still pass the timing window), and the `worker_stopped` pin catches a deep lowering (measured at polls 100: `worker_stopped=True`, `waited = 2.04` at `336e2ab77`); it passes again after restoring |
| `tests/mcp_servers/mdq/` | Regression | `uv run pytest tests/mcp_servers/mdq -n logical -m "not repo_scan" -q` | green, no new failure against `tools/known_test_failures_baseline.txt` |
| whole diff | Static | `uv run ruff format --check <changed files>`, `uv run ruff check <changed files>`, `uv run mypy --no-namespace-packages scripts/ tests/ tools` | no new finding |
| whole suite | Regression and timing | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan" --durations=25 -q` then `uv run python tools/compare_test_baseline.py` | the same registered failures as the baseline, and a recorded five-slowest list with this node below 15 s |
| `rules/toolchain.md` | Consistency | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`, `uv run python tools/run_validation_gates.py` | size under the 20480 B ceiling; every applicable gate `Pass`, exit 0 |

## Risks
- **Risk**: the `PRAGMA` exemption is a string match against statements produced by
  `apply_connection_pragmas` (`scripts/db/helper.py:49-52`), so a production change that adds a
  non-`PRAGMA` setup statement would silently restore the overhead → **Mitigation**: the exemption
  is a single named condition in the stand-in with a comment naming the measured three statements,
  and Phase 2's full-suite `--durations=25` run re-measures the node, so a restored overhead shows
  up in the recorded timing statement.
- **Risk**: a poll count tuned to this host's idle timing could flake under `-n logical --cov`
  load → **Mitigation**: `REQ-002` derives the count from the production drain interval so one
  simulated statement outlives the 5.05 s deadline, `REQ-003` pins the drain-pending outcome, and
  `UNK-01` records the measured alternatives (450 and 300 polls pass single-node) for the owner to
  adopt only after repeated green suite runs.
- **Risk**: reading the cancellation record couples the node to the log format the search path
  emits (`scripts/mcp_servers/mdq/search.py:236-245`, `scripts/shared/formatters.py:50-56`) →
  **Mitigation**: pin the `worker_stopped=` field only, on the record the node already produces, and
  keep the existing no-raw-query-text assertion: the record carries the hashed identifier
  (`query=abf88358ccec9ac1`), never the query text.
- **Risk**: reducing a `contract`-marked test can be mistaken for weakening it → **Mitigation**:
  `REQ-004` keeps every existing bound, marker and citation, `AC-4` checks them in the diff, and
  the recorded failing run at polls 100 demonstrates that the guard still fails when the simulated
  statement is too short.
- **Risk**: `rules/toolchain.md` section 6 could be rewritten from the prediction in `UNK-02`
  instead of a measurement, leaving a stale claim → **Mitigation**: Phase 2 runs the same command the
  statement already names before editing the sentence, and `AC-5` requires the measured value.
- **Risk**: the seven sibling nodes change timing too (measured 2.77 s to 0.17 s for
  `test_repeated_timeouts_do_not_leak_connections`), which could expose a latent ordering or
  timing assumption in another mdq test → **Mitigation**: Phase 3 runs the module ordered and
  shuffled and the whole `tests/mcp_servers/mdq/` directory, and the baseline comparison names any
  new failure.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: stand-in edit in `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` (rows 1) | In Progress | — | — | procedure: implementations/20261213-204700_01_tests_mcp_servers_mdq_test_mdq_search_cancellation.py.md |
| 2 | Phase 2: suite re-measurement and `rules/toolchain.md` timing statement (row 2) | In Progress | — | — | procedure: implementations/20261213-204700_02_rules_toolchain.md.md |
| 3 | Phase 3: verification (no target row) | Pending | — | — | no procedure document: the Plan's verification phase is executed by the two rows' Validation plans |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-204700_01_tests_mcp_servers_mdq_test_mdq_search_cancellation.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261213-204700_02_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261212-215343_cancelexec001_the-mdq-cancellation-drain.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-151930
- **Evidence revision**: 19d8892380e097d68c681c81e69abccc73242ffa
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` rows 1-2; statement trace at `43f827d89` (five `execute()` calls, three `PRAGMA` setup, 36.7 s of 61.21 s) | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-6 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Implementation Intent` rows 1-2; measured node times 61.30 s at polls 1200, 12.26 s at 600, 9.28 s at 450, 6.22 s at 300 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-6 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Explicit in issue |
| REQ-003 | Plan verification correction: polls 100 reports `worker_stopped=True` and fails the timing window at `waited = 2.04`; `scripts/mcp_servers/mdq/search.py:236-245` | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-6 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Constraints` rows 1-2 and `Acceptance Criteria` rows 2-3 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-6 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Explicit in issue |
| REQ-005 | Issue `Constraints` row 1 (`DRAIN_INTERVAL_SEC` unchanged) and `Out of Scope` | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-6 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Explicit in issue |
| REQ-007 | Issue `Acceptance Criteria` rows 4-5 and `Testing Expectations` | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-6 | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` row 3 and `Documentation Impact`; `rules/toolchain.md` section 6 records 60.61 s at `6004242a7` | `rules/toolchain.md` | 2, 3 | AC-5 | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-204700 -->
