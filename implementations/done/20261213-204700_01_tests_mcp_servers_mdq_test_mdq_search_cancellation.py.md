## Goal

Cut the bounded-drain node's 61 s cost to the wait its contract is actually about, and pin the
condition that cost exists to create, without weakening any existing assertion (REQ-001 stand-in
`PRAGMA` exemption, REQ-002 derived poll constant, REQ-003 two guards, REQ-004 nothing weakened).

## Scope
**Release unit**: N/A: no release unit

- One test module: the `RecordingConnection.execute` stand-in, one module-level constant, and one
  node (`TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain`).
  No production file changes, and no new test node is added (the Issue's Testing Expectations add
  none).
- `rules/toolchain.md` (row 2) re-measures the whole suite after this row lands, so row 2's timing
  statement depends on this document's edit landing first (Plan `Implementation steps` 1 then 2).

## Assumptions

- The Plan's row 1 `Related Tests` cell reads `itself`: naming the row's own path makes
  `tools/check_plan_target_rows.py` report the row as a companion of itself (`companion: seq 1 ...
  <- row 1`), the quirk the issue
  `issues/done/20261213-170618_rowself001_target-rows-self-reference.md` tracks (archived since the
  Plan was written, and planned as
  `plans/20261214-005404_rowself001_target-rows-self-reference.md`). Re-verified 20261214, the tool
  still skips only the literal `itself` (`tools/check_plan_target_rows.py:44-47`) and counts a
  self-named cell, so the quirk stands. This row has no code row to accompany, so it stays a
  standalone row carried by this document.
- `tools/check_plan_target_overlaps.py` pairs this Plan with
  `plans/done/20261213-170138_mypyhook001_measure-the-mypy-hook.md` on `rules/toolchain.md`:
  compatible, not a conflict. That Plan (archived at `plans/done/`, its procedure
  `implementations/20261213-233323_01_rules_toolchain.md.md` still pending) writes mypy timings into
  that file's section 2 and registers `NC-022` in `docs/00_governance/`; this Plan's row 2 rewrites
  the section 6 five-slowest-tests sentence. Neither reads the other's section.
- A connection-setup `PRAGMA` is not the "statement long enough for the handler to be consulted" the
  module docstring models (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py:18-20`), so
  exempting it changes what is simulated, not what is asserted (Plan Assumptions).
- The `worker_stopped` pin is assertable through `caplog`: a root-logger handler captured
  `op=mdq_search query=<hash> code=timeout outcome=cancellation timeout_sec=0.05
  drain_interval_sec=5.0 worker_stopped=False` from this node at `336e2ab77`, and
  `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py:344` already uses
  `caplog.set_level(logging.INFO, logger=...)` in this package. Pin the `worker_stopped=` field only,
  not the whole line (Plan Risks mitigation).
- `time.sleep`-based simulation never finishes early, so the worker's pending state is monotone in the
  poll count (Plan Assumptions); the measured margin at `336e2ab77` is 600 polls 12.34 s, 450 9.84 s,
  300 6.78 s (all pass), 100 fails.

## Design decisions

- Exempt by statement shape, not by call order: one named predicate matching the `PRAGMA` prefix
  covers the setup statements `apply_connection_pragmas` issues (`scripts/db/helper.py:52-56`),
  including the configured `busy_timeout` value, and keeps the polling loop for every other statement.
- Derive the poll count from the production constant so the simulated statement outlives the caller's
  deadline (`search_timeout_sec` 0.05 s patched at `:144`, plus the 5.0 s drain) by the slack the
  node's own timing window allows (`:257` accepts up to `drain + 1.0`).
- Pin the drained-but-not-stopped condition twice (REQ-003): the emitted record's
  `worker_stopped=False` (`scripts/mcp_servers/mdq/search.py:236-245`) and a margin assertion on the
  configured simulated duration. Measured at HEAD the timing window alone does not fail below 600
  (polls 450 and 300 pass), so the margin assertion is what turns a quiet pass into a failure, while
  the record pin catches the drain actually succeeding (polls 100).

## Alternatives considered

- Lowering `scope.polls` alone: rejected. Measured 31.26 s at polls 600 with `PRAGMA` polling kept —
  36.2 s of the 61.35 s baseline is polling applied to connection setup, so the 15 s ceiling of `AC-1`
  is unreachable.
- Lowering `POLL_INTERVAL_SEC` (`:48`): rejected. It models the cadence SQLite consults the progress
  handler at, every `check_every` VM steps (`scripts/db/helper.py:188-200`), so changing it changes
  what the stand-in models (`REQ-002`).
- A literal list of the three setup statements instead of the prefix match: rejected. `busy_timeout`
  carries the configured value (`config/mdq_mcp_server.toml:92-95`) and the write path adds
  `PRAGMA foreign_keys=ON` (`scripts/db/helper.py:55-56`), so an exact list breaks on config changes.
- A new dedicated node for the pin: rejected. The Issue adds no test, and the node already produces
  the record the pin reads.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_search_cancellation.py`

### Procedure

- After `POLL_INTERVAL_SEC` (`:48`): add the module-level constant `DRAIN_PENDING_POLLS` (new), valued
  `int((search_module.DRAIN_INTERVAL_SEC + 1.0) / POLL_INTERVAL_SEC)` (600 at the current 5.0 and
  0.01), with a comment naming what it guarantees — the simulated search statement outlives the
  bounded drain by the timing window's slack. `search_module` is already imported at `:34`.
- `RecordingConnection.execute` (`:78-85`): before the polling loop, delegate to the real connection
  (`super().execute(sql, parameters)`) when the statement is connection setup, decided by
  `_is_connection_setup_statement` (new), a module-level predicate on `sql.lstrip().upper()` that
  matches the `PRAGMA` prefix. Its comment names the three statements measured
  (`PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, `PRAGMA busy_timeout=5000`) and their source
  `scripts/db/helper.py:49-56`. Keep the loop, the handler check, the `interrupted` flag, and the
  `sqlite3.OperationalError("interrupted")` raise unchanged for every other statement (`REQ-001`).
- `TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain`
  (`:233-258`): replace `scope.polls = 1200` (`:244`) with `scope.polls = DRAIN_PENDING_POLLS`
  (`REQ-002`), add `caplog` to the signature, and after `waited = asyncio.run(measure())` (`:255`)
  add the two guards (`REQ-003`):
  - `caplog.set_level(logging.INFO, logger="mcp_servers.mdq.search")` before the call, and one
    captured message carrying both `outcome=cancellation` and `worker_stopped=False`; `scripts/shared/formatters.py:50-56`
    renders a bool as its Python text, so the pinned substring is `worker_stopped=False`.
  - `assert scope.polls * POLL_INTERVAL_SEC >= drain + 1.0`, i.e. the configured simulated duration
    outlives the drain by the margin the derived constant encodes.
  - Add `logging` to the import block (`:25-31`).
- Leave unchanged in that node: the `drain` lookup and `assert 0 < drain <= 10.0` (`:239-241`),
  `scope.ignore_handler = True` (`:245`), the in-loop measurement (`:247-255`), the timing window
  (`:257`), and `assert not _search_connection(scope).interrupted` (`:258`) (`REQ-004`).

### Method

- Three edits, one per site: the new constant, the stand-in guard clause plus its predicate, and one
  node's poll value plus two assertions. No assertion bound, marker, or citation moves (`AC-4`).
- Do not touch `POLL_INTERVAL_SEC` (`:48`), `pytestmark` (`:46`), the module docstring's requirement
  citation (`:4-6`), or the other nodes' own poll counts (`:222`, `:266`, `:275`, `:302`, `:326`).
- Run the negative check (`AC-3`) by temporarily lowering the derived constant, confirming the node
  fails, then restoring it in the same working tree before committing.

### Details

- Measured at `336e2ab77` through a read-only pytest plugin under `/tmp/opencode` that re-implemented
  the stand-in loop over `sqlite3.Connection.execute` with no repository file modified: baseline node
  61.35 s and module 8 passed in 68.44 s; 25.16 s with the `PRAGMA` exemption alone; 31.26 s with
  polls 600 alone; 12.34 s with both, module 8 passed in 13.48 s. Setup attribution: 36.2 s of the
  61.35 s baseline (the Plan's `43f827d89` trace measured 36.7 s of 61.21 s over five `execute()`
  calls, three of them `PRAGMA`).
- Floor measurements (same plugin, `PRAGMA` exempt): 600 polls 12.34 s pass, 450 9.84 s pass, 300
  6.78 s pass, 100 fails with the record reading `worker_stopped=True` and
  `assert drain - 0.5 <= waited <= drain + 1.0` seeing `waited = 2.04`. Polls 450 and 300 pass the
  timing window, so only the margin assertion fails them — the reason `REQ-003` adds two guards.
- The sibling nodes drop with the exemption because they too paid the setup cost with their 30-poll
  counts: `test_repeated_timeouts_do_not_leak_connections` 2.77 s to 0.17 s,
  `test_active_connections_never_exceed_the_limit` 1.85 s to about 0.2 s (measured in the emulated
  module run).
- The node keeps measuring the caller's wait inside `measure()`: `asyncio.run` joins the executor
  thread at shutdown, so wrapping it outside would measure the worker instead (`:247-248`).

## Compatibility considerations

- The module stays `contract`-marked (`:46`), so a failure here blocks in CI (`rules/toolchain.md`
  section 6 taxonomy note); lowering a poll count is made visible instead of quiet.
- `rg -n "POLL_INTERVAL_SEC|scope.polls|DRAIN_INTERVAL_SEC" tests/` finds no other test reading this
  module's stand-in constants, and no importer of the module exists (`Plan Affected areas`), so no
  other test pins these values.
- The `PRAGMA` prefix exemption keeps the exemption inert if the production pragma list changes: the
  overhead returns and the next section 7 `--durations=25` run records it (Plan Risks mitigation).

## Security considerations

- N/A: test-only. The pin reads only `worker_stopped=`, and the record it reads carries the hashed
  identifier (`query=abf88358ccec9ac1`), never query text; the module's existing no-raw-query-text
  assertion in `test_stop_event_interrupts_the_statement_and_the_connection_is_closed` (`:230-231`)
  stays.

## Rollback considerations

- N/A: revert the commit. No stored state, no production file, and no other test depends on the poll
  count.

## Validation plan

- `uv run pytest "tests/mcp_servers/mdq/test_mdq_search_cancellation.py::TestStopEventAndBoundedDrain::test_caller_waits_for_the_worker_inside_the_bounded_drain" -p no:randomly --durations=1 -q`: call time at most 15 s against the measured 61.15 s at `336e2ab77` (`AC-1`).
- `rg -n "1200" tests/mcp_servers/mdq/test_mdq_search_cancellation.py`: no poll-count literal, and the constant resolves to 600 (`AC-2`).
- Negative check: temporarily lower the constant, run the node, expect a failure (margin assertion below 600; `worker_stopped` pin at a deep lowering), restore it (`AC-3`).
- `git diff` review of the module: no assertion bound, the `pytestmark` line, the docstring citation, and every other node's `scope.polls` unchanged (`AC-4`).
- `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q --durations=8`: 8 passed, module total 13-15 s against the measured 68.44 s; then the same command with `-p no:randomly` and without it (`AC-6`, `REQ-007`).
- `uv run pytest tests/mcp_servers/mdq -n logical -m "not repo_scan" -q`: green (`REQ-007`).
- `uv run ruff format --check tests/mcp_servers/mdq/test_mdq_search_cancellation.py`, `uv run ruff check tests/mcp_servers/mdq/test_mdq_search_cancellation.py`: pass.
- `uv run mypy --no-namespace-packages scripts/ tests/ tools` as listed cannot run at HEAD: it aborts with `Duplicate module named "conftest"` (`tests/mcp_servers/conftest.py` and `tests/eventbus/conftest.py`), which is unrelated to this change. The repository gate scope is `pyproject.toml` `[tool.mypy] files` = `scripts/`, `tests/eventbus`, `tools`, the same invocation CI and the pre-commit hook use, and it passes (731 source files). Checked directly, this module carries the pre-existing `arg-type` finding on `super().execute(sql, parameters)` with `parameters: object`, one finding at HEAD at `:85` and two after the guard clause adds the second call site at `:96`. It is outside the gate scope, so CI and pre-commit report nothing from it. The single-call-site alternative, wrapping the loop in `if not _is_connection_setup_statement(sql)`, would hold the count at one but forces `ruff format` to split the existing handler-check line that `AC-4` keeps unchanged, so the procedure's shape is kept and the finding is recorded rather than suppressed.
- `uv run python tools/run_validation_gates.py` (fast mode): `check_mock_patch_targets`, `check_adr_invariant_matrix`, `check_adr_reference`, `check_adr_structure`, `check_test_taxonomy` all `Pass`.

## Completion criteria

- The node runs in at most 15 s and the module in 13-15 s, all eight nodes pass both ordered and
  shuffled, and no `1200` poll literal remains (`AC-1`, `AC-2`, `AC-6`).
- The node fails when the poll constant is lowered, through the margin assertion or the
  `worker_stopped` pin, and passes again once restored (`AC-3`).
- The diff of this file adds the constant, the predicate, and the two guards, and changes no existing
  assertion bound, marker, or citation (`AC-4`, `REQ-004`), with `scripts/mcp_servers/mdq/search.py`
  still reporting `DRAIN_INTERVAL_SEC = 5.0` (`AC-5`).

## Out of Scope

- `scripts/mcp_servers/mdq/search.py`, `DRAIN_INTERVAL_SEC`, and `scripts/db/helper.py` (`REQ-005`);
  the `benchmark` rows in `tests/mcp_servers/mdq/test_mdq_benchmark.py`; the `rules/toolchain.md`
  timing statement (row 2); the whole-suite `--durations=25` run (Plan step 2); any `docs/*.md`
  change (Plan Documentation Impact reports none).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `DRAIN_PENDING_POLLS` (new) and the `PRAGMA` exemption predicate in the stand-in | Completed | 20261214-073641 | 20261214-073641 | Files - tests/mcp_servers/mdq/test_mdq_search_cancellation.py. Step 3a verified every claim against current source, every path-line citation resolves. Two stale claims corrected in the document - the rowself001 issue is archived at issues/done/ and the tool still counts a self-named cell, and the mypyhook001 plan is archived at plans/done/ with its toolchain procedure still pending, so the section 2 versus section 6 split still holds. The predicate is a guard clause at the top of execute, as the procedure states. |
| 2 | Re-measure the node and module and confirm `AC-1` and `AC-2` | Completed | 20261214-073641 | 20261214-073641 | values recorded in Details Measured after the edit - node 12.26 s call against the 61.35 s baseline, AC-1 met at the 15 s ceiling. Module 8 passed in 13.32 s ordered with -p no:randomly and 13.31 s shuffled, inside the 13-15 s band. No 1200 literal remains and the constant resolves to 600, AC-2 met. Under the documented section 7 coverage command the node measures 12.24 s call, inside the band, and the batch run at the end of the batch is the record row 2 writes. |
| 3 | Add the record pin and the margin assertion to the bounded-drain node | Completed | 20261214-073641 | 20261214-073641 | `REQ-003`, `REQ-004` |
| 4 | Run the negative check by lowering the constant, then restore it | Completed | 20261214-073641 | 20261214-073641 | `AC-3` Negative check with the constant temporarily lowered and then restored in the same working tree. At polls 300 the node fails on the margin assertion at 6.72 s, matching the Plan measurement. At polls 100 the timing window fails first with waited 2.03 s while the captured record reads worker_stopped=True, so the margin assertion is the guard for a quiet pass below 600 and the pin is the guard for the drain succeeding. caplog captures the record from logger mcp_servers.mdq.search at INFO. AC-3 met. |
| 5 | Add or update tests per Validation plan | N/A | — | — | this row is the test change; the Issue adds no new test |
| 6 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-075614 | 20261214-075614 | module, directory, ruff, mypy Validation sequence run after the edit, ruff format check and ruff check pass. The mypy line as the procedure lists it cannot run at HEAD, the full paths abort with Duplicate module named conftest, unrelated to this change, so the gate scope from pyproject.toml tool.mypy files was used, the same invocation CI and the pre-commit hook use, and it passes over 731 source files. Checked directly this module carries the pre-existing arg-type finding on super().execute with parameters typed object, one finding at HEAD and two after the guard clause adds a second call site, outside the gate scope so CI reports nothing from it. The single-call-site alternative was tried, it holds the count at one but forces ruff format to split the handler-check line that AC-4 keeps unchanged, so the procedure shape is kept and the finding is recorded rather than suppressed. Module 8 passed ordered and shuffled, tests/mcp_servers/mdq with -n logical and not repo_scan passed 717 in 81.94 s, run_validation_gates.py exits 0 with every applicable gate Pass. |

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
- **Requirement ID**: `REQ-001` (stand-in `PRAGMA` exemption), `REQ-002` (derived poll constant), `REQ-003` (drain-pending pins), `REQ-004` (nothing weakened), `REQ-005` (no production change), `REQ-007` (module and directory stay green); `AC-1`, `AC-2`, `AC-3`, `AC-4`, `AC-6`
- **Source issue**: `issues/20261212-215343_cancelexec001_the-mdq-cancellation-drain.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-151930_cancelexec001_the-mdq-cancellation-drain.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-204700
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`
