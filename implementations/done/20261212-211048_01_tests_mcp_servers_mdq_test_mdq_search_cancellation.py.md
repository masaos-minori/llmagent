# Procedure 20261212-211048_01 — `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`

Plan: `plans/done/20261211-101642_testfail002_mdq-test-fixed-timeout.md` (table row 1)

## Goal

Add an autouse fixture to `TestConnectionPerSearch` that raises `search_timeout_sec` on the
`service` fixture to 5.0 s, so the two normal-search tests cannot be turned red by host load
(REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only the body of `TestConnectionPerSearch` (one added fixture). The `service` fixture
(line 136, sets 0.05), `TestStopEventAndBoundedDrain`, `TestBoundedConcurrencyAndLeak`, and every
assertion stay unchanged. No file under `scripts/` changes, and no sleep or retry is added to a
test body.

## Assumptions
- Verified 20261212: the module holds 8 tests; the class is at line 166 with the two tests at lines
  167 and 181; the module contains no autouse fixture, so the fix has not landed.
- Verified 20261212 (injection, reverted): `POLL_INTERVAL_SEC` 0.01 to 0.2 plus `polls` 1 to 3
  makes both tests fail with the recorded `MdqConsistencyError: Search timed out` shape on
  unmodified code (2 failed in 4.49 s), which reproduces the 2026-12-11 host-load failure.
- Timeout reachability (corrected 20261212): the worker runs in `asyncio.to_thread` and the caller
  enforces the budget in `search_docs` (`scripts/mcp_servers/mdq/search.py` lines 133-139,
  `_await_with_bounded_drain` at line 205), so delaying the service connection accessor cannot
  reproduce the failure; the stand-in's `execute` polling is what the budget measures.

## Design decisions
- A class-level autouse fixture declaring `service` and `monkeypatch` runs after the `service`
  fixture (fixture dependency order), so its `search_timeout_sec = 5.0` replaces the 0.05 value for
  exactly this class (REQ-001), and monkeypatch restores the attribute afterwards.
- 5.0 s is the "several seconds" of the Plan Assumptions: far above any one-row search delay on
  this host, short enough that a genuinely hung search still fails within a run.

## Alternatives considered
- Raising the `service` fixture default: rejected (Out-of-Scope, and it would weaken the
  cancellation tests that depend on 0.05).
- Accessor-level delay injection for verification: rejected (20261212 correction — the search path
  owns its connection through the helper, which the `used == []` assertion pins).

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_search_cancellation.py`

### Procedure
1. Inside `class TestConnectionPerSearch:`, before `test_each_search_owns_its_own_connection_and_closes_it`,
   add:
   ```python
    @pytest.fixture(autouse=True)
    def generous_search_timeout(
        self, service: MdqService, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Neither test exercises the timeout; a loaded host must not turn a 50 ms budget red
        (testfail002 REQ-001). The cancellation tests keep the fixture's 0.05 s.
        """
        monkeypatch.setattr(service, "search_timeout_sec", 5.0)
   ```
2. Change nothing else.

### Method
- One insertion; verify with `git diff` that only the class body changed (AC-3).

### Details
- N/A: covered by Procedure.

## Compatibility considerations
- The module carries `pytestmark = pytest.mark.contract` and the taxonomy gate
  (`check_test_taxonomy.py`): adding a fixture changes no test function, so classification counts
  are unchanged.
- The docstrings of the two tests stay untouched.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- Revert the commit; the tests return to the inherited 0.05 s budget.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/mcp_servers/mdq/test_mdq_search_cancellation.py -q` | 8 passed |
| 2 | Injection check: `POLL_INTERVAL_SEC` 0.2 and `polls` 3 with the fixture present | class passes (it failed 2/2 without the fixture, measured 20261212) |
| 3 | `uv run pytest tests/mcp_servers/mdq -n logical -q` | no timeout failure |
| 4 | `uv run ruff check` and `uv run ruff format --check` on the file | clean |
| 5 | `uv run python tools/run_validation_gates.py` | applicable gates Pass |

## Step notes
- 20261212: implemented; measured outcomes in the commit record.
