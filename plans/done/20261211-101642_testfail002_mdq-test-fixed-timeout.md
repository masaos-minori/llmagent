## Goal
- Stop the two connection-ownership tests of `TestConnectionPerSearch` from depending on the fixture's 0.05 s search timeout, so a loaded host cannot turn them red, while the cancellation tests keep the short timeout.

## Priority
Low

## Scope
- **In-Scope**: give the tests of `TestConnectionPerSearch` that run a normal search a search timeout that a loaded host cannot exceed (several seconds), through a class-level override applied after the `service` fixture; leave the timeout-dependent tests unchanged.
- **Out-of-Scope**: production search timeout behavior and the cancellation implementation; other flaky tests; the audit restore test (testfail001); changing the `service` fixture's default timeout.
- **Dependencies**: N/A: none. No open Issue or Plan targets this test file.

## Background
- The `service` fixture sets `search_timeout_sec` to 0.05 so the stand-in's simulated long statement times out (`tests/mcp_servers/mdq/test_mdq_search_cancellation.py` lines 133-150).
- `TestConnectionPerSearch` (line 166) has two tests that run a normal one-row search and only count connections: `test_each_search_owns_its_own_connection_and_closes_it` (line 167) and `test_search_path_owns_its_connection_through_the_shared_helper` (line 181). Neither exercises a timeout, but both inherit the 0.05 s budget through `service`.
- In the full run of 2026-12-11 (`pytest -n logical`) the second test failed with `TimeoutError: search exceeded 0.05s` wrapped in `MdqConsistencyError: Search timed out after 0.05s` (raised in `_search`, line 156). Standalone runs of the module pass (8 tests). One occurrence was observed, so the rate is unknown. Corrected 20261212: no `_search` function exists; the timeout is raised in `search_docs` (`scripts/mcp_servers/mdq/search.py` lines 133-139, which awaits `_await_with_bounded_drain`, line 205, over the `_search_docs_structured` worker, line 326). Re-measured 20261212: the module holds 8 tests, `TestConnectionPerSearch` is at line 166 with the two tests at lines 167 and 181, the `service` fixture is at line 136, and the module contains no autouse fixture.
- `TestStopEventAndBoundedDrain` and `TestBoundedConcurrencyAndLeak` rely on the stand-in's polling and the short timeout, so they keep the fixture default.

## Problem
A test that checks connection ownership fails whenever the host is busy enough to stretch a one-row search past 50 ms, so the default full run is intermittently red for a reason unrelated to the code under test.

## Reason for Change
A flaky failure in the default full run hides real regressions and trains reviewers to ignore red suites. The fix is local to one test module.

## Implementation Intent
Add a class-level autouse fixture in `TestConnectionPerSearch` that sets `search_timeout_sec` on the `service` to a generous value after the fixture builds it, so only the two normal-search tests change. No sleeps, retries, or production changes.

## Requirements
- `REQ-001`: The two tests of `TestConnectionPerSearch` MUST run with a search timeout of several seconds (the override applies only inside that class) so a delay of 50 ms or more does not fail them.
- `REQ-002`: The cancellation and drain tests (`TestStopEventAndBoundedDrain`, `TestBoundedConcurrencyAndLeak`) MUST keep the fixture's 0.05 s timeout and stay unchanged.
- `REQ-003`: No file under `scripts/` changes and no sleep or retry is added.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Add an autouse fixture to `TestConnectionPerSearch` that raises `search_timeout_sec` on the `service` fixture for the two normal-search tests | Both tests inherit a 0.05 s budget they do not exercise | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | Class and tests at lines 166-203; fixture at lines 133-150; failure log of the 2026-12-11 full run (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Verified |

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
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/mdq_service.py` | Defines `MdqService.search_timeout_sec` and the search path the test uses | REQ-001 |
| `scripts/mcp_servers/mdq/search.py` | The `search_docs` tool path that enforces the timeout | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): the two tests pass when the search is artificially delayed by more than 50 ms (the stand-in polls with a 0.2 s interval) while their assertions hold; before the change they fail under the same delay (mechanism corrected 20261212).
- AC-2 (REQ-002): `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` passes (8 tests) and the timeout-dependent tests are unchanged.
- AC-3 (REQ-003): `git diff --stat` shows only the test file; no sleep or retry is added to the tests.

## Tests
- `REQ-001`: delay-injection check (corrected 20261212: temporary local patch of the stand-in — `POLL_INTERVAL_SEC` raised to 0.2 and `CancellationScope.polls` raised to 3 — because the search path does not use the service connection accessor): the old tests fail, the changed tests pass; the patch is not committed.
- `REQ-002`: run the module alone and together with the whole `tests/mcp_servers/mdq` directory under `-n logical`.
- `uv run ruff check` and `uv run ruff format --check` on the file.

## Documentation Impact
N/A: test-only change; no `docs/*.md` requires updating.

## Assumptions
- The `service` fixture returns the `MdqService` whose attribute `search_timeout_sec` is read at search time (the fixture itself sets it with `monkeypatch.setattr(svc, "search_timeout_sec", 0.05)`), so a later `monkeypatch.setattr` in a class-level fixture takes effect.
- A value of 5 seconds is enough for a one-row search under any load seen on this host; the exact value is the implementer's choice within "several seconds".

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How often the failure occurs under the parallel run | One occurrence observed | None needed; the fix removes the dependence | False |
| UNK-02 | Whether other mdq tests that inherit the 0.05 s budget without exercising a timeout have the same exposure | Only the two tests of this class were checked | A follow-up Issue if another failure is seen | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Modify | Low: one test class | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (1 file, no interface, no schema), decided in Step 3. Python quality baseline: `N/A: no Python target under scripts/ or tools/`.
- Change sketch: inside `TestConnectionPerSearch`, an autouse fixture taking `service` and `monkeypatch` sets `search_timeout_sec` to a larger value; fixtures run in dependency order, so it applies after the short timeout is set. No other class is touched.
- Timeout reachability (checked 20261212): the worker runs in `asyncio.to_thread` and the caller enforces the budget through `_await_with_bounded_drain`, so the delay that matters is inside the stand-in's `execute`, not in the service connection accessor.
- Consumer scan and predictable fallout: no symbol, tool, instruction file, or count changes — not affected.

## Implementation steps
1. **Phase 1: Override the timeout for the two tests**
   - [ ] Add the class-level fixture and run the module (REQ-001, REQ-002, REQ-003; `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`)
2. **Phase 2: Verification**
   - [ ] Run the delay-injection check, the mdq directory under `-n logical`, ruff, and `uv run python tools/run_validation_gates.py` (REQ-001, REQ-002; `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Unit | `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` | 8 passed |
| `tests/mcp_servers/mdq` | Load | `uv run pytest tests/mcp_servers/mdq -n logical -q` | No timeout failure |
| `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | Delay injection | Corrected 20261212: delay the stand-in, not the accessor — `POLL_INTERVAL_SEC` 0.01 to 0.2 and `CancellationScope.polls` 1 to 3, run the class, revert (patching `service._get_db_connection` cannot slow the search because the search path owns its connection through the helper, which the `used == []` assertion pins) | Changed tests pass; the old ones fail |

## Risks
- **Risk**: the larger timeout hides a real timeout regression → **Mitigation**: the cancellation tests keep 0.05 s and are the ones that verify timeout behavior.
- **Risk**: the class-level fixture runs before the short timeout is set and is overwritten → **Mitigation**: it depends on `service`, so it runs after it; the delay-injection check proves the override takes effect.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Override the search timeout for `TestConnectionPerSearch` | Completed | 20261212-212219 | 20261212-212219 | class-level autouse fixture sets search_timeout_sec to 5.0; module 8 passed standalone |
| 2 | Delay-injection check, mdq directory run, lint, and validation gates | Completed | 20261212-212219 | 20261212-212219 | injection (POLL_INTERVAL_SEC 0.2, polls 3) fails 2/2 before the fixture and passes 2/2 after it; tests/mcp_servers/mdq 731 passed under -n logical; ruff clean; fast validation gates Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-100603_testfail002_mdq-test-fixed-timeout.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-101642
- **Evidence revision**: 4d4c0bdf526d7910dfcf1b7c123af983fdfff19c
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 2 | AC-1, AC-2, AC-3 | Module run; delay or host check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (keep assertions); Acceptance Criteria | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 2 | AC-1, AC-2, AC-3 | Mutation or module run | Explicit in issue |
| REQ-003 | Issue Constraints | `tests/mcp_servers/mdq/test_mdq_search_cancellation.py` | 1, 2 | AC-1, AC-2, AC-3 | `git diff --stat`; validation gates | Explicit in issue |
