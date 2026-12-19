# Plan: Stop intermittent test failures in parallel full-suite runs

## Goal
- Make the four flaky tests order- and load-independent: reset the process-global DB metric collectors before every eventbus test so `/health` healthy-status assertions see only the current test's samples, and remove the load-sensitive scheduling guards from the git repo-path property test, without changing any assertion.

## Priority
Medium

## Scope
- **In-Scope**: a new autouse reset fixture in `tests/eventbus/conftest.py` for the three DB metric collectors; `@settings` on `test_check_repo_path_equivalence`; per-test root-cause records in the commit message; the AC verification loops
- **Out-of-Scope**: other tests; CI configuration changes (the 2026-12-18 CI red runs are `lint`/`ruff-format` hook failures, not test failures — reported separately); any `scripts/` change including the health endpoint's since-process-start averaging design (UNK-02); registering tests in `tools/known_test_failures_baseline.txt` (the plan fixes, it does not register); the `ruff-format` local-vs-CI divergence itself
- **Dependencies**: N/A: none
  - **Depends on**: N/A: none

## Background
Two 2026-12-18 full-suite runs (`-n logical`) failed four tests that pass when run alone: `tests/eventbus/test_eventbus_subscribe.py::test_health_ok` (asserted 200, received 503) and `tests/eventbus/test_eventbus_slow_consumer.py::TestSlowConsumer::test_health_reports_slow_consumer_count` in one run, `tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence` in the other, plus a historical note on `tests/eventbus/test_eventbus_app_isolation.py::test_two_clients_different_db`. Step 2 verified the mechanism: the three eventbus tests assert a healthy `/health` response, and `scripts/eventbus/health_route.py` turns 503 from `lock_wait_avg > 0.01` / `query_dur_avg > 0.05` computed from `Histogram` objects that live at module level in `scripts/eventbus/route_helpers.py` and accumulate every sample recorded by every test in the same pytest process (a scratch probe injected 20 slow query samples and 20 lock-wait samples, then a fresh `TestClient` read returned 503 with `degraded_reasons` `lock_wait_high` and `query_duration_high`; unregistering and re-registering fresh objects in both `route_helpers` and `health_route` restored 200). The git property test has no external state; its only load-sensitive parts are Hypothesis's per-example wall-clock deadline and the enforced `too_slow` health check. Step 2 also confirmed the repository has a known-failure registration mechanism (`tools/known_test_failures_baseline.txt`, empty, `--add` requires owner approval) and that CI shows none of these four tests failing.

## Problem
Cross-test contamination in shared worker processes makes assertions depend on which tests ran before them. The eventbus DB metric collectors are created once per process; `run_with_db_lock` observes lock-wait and query-duration samples for every eventbus test on the worker, `get_histogram_avg` averages them from registration onward, and any later test on that worker asserting a healthy `/health` can receive 503 (the `/health` read itself records samples through `run_with_db_lock`, so contention amplifies under oversubscription). The Issue's opening guesses — a startup/readiness race and host path state — are replaced by this mechanism (Step 2): a scratch probe reproduces exactly the observed 503 symptom with injected samples, the health triggers other than the two averages are driven by per-test app state that cannot leak across fresh `TestClient` instances, and the git test body touches only its string arguments. The Hypothesis failure mode remains attributed by elimination, not direct capture (UNK-01).

## Reason for Change
The suite runs in parallel for every cycle; flakes train readers to ignore red runs and cost a retry each time.

## Implementation Intent
Clear the shared state before each test instead of chasing timing: replace the three DB metric collectors with fresh registered objects at the start of every test in `tests/eventbus/`, rebinding both modules that hold the names. For the property test, drop the per-example wall-clock deadline and make the example sequence deterministic, keeping the property, strategies, and assertion identical. Record each test's root cause in the commit message.

## Requirements
- `REQ-001`: `tests/eventbus/conftest.py` gains an autouse function-scoped fixture that, before each test in `tests/eventbus/`, replaces `eventbus.route_helpers._db_lock_wait_time`, `_db_query_duration`, and `_db_lock_contention` with freshly registered collectors of the same metric names and binds the same fresh objects into `eventbus.health_route`, unregistering the previous objects from the default registry first. The existing `_ensure_route_helpers_metrics_registered` helper stays unchanged for the mid-test re-registration calls in `tests/eventbus/test_eventbus_route_helpers_metrics.py`.
- `REQ-002`: `test_health_ok`, `test_health_reports_slow_consumer_count`, and `test_two_clients_different_db` keep their assertions byte-identical and become independent of which samples earlier tests recorded in the same worker process.
- `REQ-003`: `test_check_repo_path_equivalence` carries `@settings(deadline=None, derandomize=True)`; its `@given` strategies, property body, assertion, and `max_examples` stay unchanged, and no other test in the file gains settings.
- `REQ-004`: The commit message records the root cause per test: histogram accumulation across tests for the three eventbus tests; Hypothesis's default 200 ms deadline and enforced `too_slow` health check under load for the git test (no property divergence found).
- `REQ-005`: No assertion is weakened, skipped, or xfailed; no file under `scripts/` is modified; no test touches `/opt/llm` (the eventbus fixtures build configs on `tmp_path`); `tools/known_test_failures_baseline.txt` stays unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/eventbus/conftest.py` | Modify: add an autouse `_reset_db_health_metrics` fixture that unregisters the three DB metric collectors, registers fresh ones, and rebinds them in `eventbus.route_helpers` and `eventbus.health_route` before each test | The module-level collectors accumulate samples across all tests in one worker, making healthy-status `/health` assertions order-dependent | `REQ-001`, `REQ-002`, `REQ-005`; AC-1, AC-2, AC-3 | Collectors are module-level `Histogram`/`Counter` objects at `scripts/eventbus/route_helpers.py` lines 18-29; `run_with_db_lock`'s `_locked` observes every lock wait and query duration (`route_helpers.py` lines 149-161); `health_route.py` imports the three names directly (lines 23-25) and 503s on `lock_wait_avg > 0.01` / `query_dur_avg > 0.05` (lines 184-195) with averages from registration onward (`get_histogram_avg`, `route_helpers.py` line 32); a scratch probe showed a fresh `TestClient` returning 503 with `lock_wait_high`/`query_duration_high` after injected samples and 200 after unregister-plus-reregister in both modules, and `Histogram.clear()` leaves samples unchanged in this pinned prometheus-client (scratch probe); the file already carries autouse reset fixtures `_reset_db_conn_state` and `_reset_auth_state` and the `_ensure_route_helpers_metrics_registered` helper (checked in Step 2) | `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_slow_consumer.py`, `tests/eventbus/test_eventbus_app_isolation.py`, `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify: import `settings` from hypothesis and decorate `test_check_repo_path_equivalence` with `@settings(deadline=None, derandomize=True)` | The test's only load-sensitive parts are Hypothesis's default 200 ms per-example deadline and the enforced `too_slow` health check; the property itself has no divergence and no external state | `REQ-003`, `REQ-005`; AC-1, AC-2, AC-4 | `test_check_repo_path_equivalence` (line 130) is decorated only with `@given(st.text(), st.lists(st.text(), min_size=1))` (line 129) and its body compares two pure string implementations; `settings.default` reports `deadline 0:00:00.200000` with `suppress_health_check` empty (so `too_slow` is enforced) in hypothesis 6.155.2; a 400000-sample biased random fuzz of `relative_to` vs `is_relative_to` on Python 3.13 found 0 divergences; `.hypothesis/` contains only `constants/` and `unicode_data/`, so no counterexample was replayed (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/route_helpers.py` | Collector definitions (lines 18-29), observe points in `run_with_db_lock` (lines 149-161), and `get_histogram_avg` (line 32); MUST NOT be modified (`REQ-005`) | `REQ-001`, `REQ-005` |
| `scripts/eventbus/health_route.py` | Direct imports of the three names (lines 23-25) that the fixture must rebind, and the 503 triggers (lines 153-195); MUST NOT be modified | `REQ-001` |
| `tests/eventbus/test_eventbus_subscribe.py` | `test_health_ok` (line 168) asserts 200 and `status == "ok"`; its `client` fixture (line 24) shows the config is `tmp_path`-based; assertions MUST stay byte-identical | `REQ-002` |
| `tests/eventbus/test_eventbus_slow_consumer.py` | `test_health_reports_slow_consumer_count` (line 90) asserts 200 and gauge stability; `test_health_503_when_slow_consumer_threshold_exceeded` (line 122) is the same-file test whose slow-consumer state must keep producing 503 via its own trigger | `REQ-002` |
| `tests/eventbus/test_eventbus_app_isolation.py` | `test_two_clients_different_db` (line 47) asserts 200 on two fresh clients; assertions MUST stay byte-identical | `REQ-002` |
| `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Its fixture unregisters every collector (`REGISTRY._collector_to_names` loop, line 116) and its tests call `_ensure_route_helpers_metrics_registered()` mid-module (lines 129-262); the new autouse fixture must interoperate with this flow | `REQ-001` |
| `tools/known_test_failures_baseline.txt` | The repository's known-failure registration mechanism the Issue asks about; empty today and MUST NOT be changed by this Plan (`REQ-005`) | `REQ-005`, UNK-02 |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-002`, `REQ-003`): ten consecutive filtered full-suite parallel runs (`uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" -n logical -q`, the documented filtered full suite of `rules/toolchain.md` section 6, the same run class `tools/select_cycle_tests.py` delegates) on this host show none of the four tests failing.
- AC-2 (`REQ-002`, `REQ-003`): each fixed test still fails when the behavior it checks is broken, shown by two scratch probes left outside the repository: (a) with the new fixture in place, observing slow samples inside a single test then reading `/health` returns 503 with `lock_wait_high` or `query_duration_high` and the healthy-assert test fails; (b) with `new_impl` temporarily made wrong (e.g. comparing against `a + "x"`) the property test falsifies with a stored counterexample.
- AC-3 (`REQ-001`): `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` pass, with `tests/eventbus/test_eventbus_route_helpers_metrics.py` and `tests/eventbus/test_eventbus_health.py` green in both modes.
- AC-4 (`REQ-003`, `REQ-005`): `uv run pytest tests/mcp_servers/git/test_mcp_git.py -q` passes; `uv run ruff format --check`, `uv run ruff check`, and `uv run mypy` report no findings on both target files; `git diff --name-only` after implementation lists exactly the two target files and no file under `scripts/`.
- AC-5 (`REQ-004`): the implementation commit message names all four tests and states each root cause as recorded in `REQ-004`.

## Tests
- Regression on the four flaky tests (`REQ-002`, `REQ-003`): `uv run pytest tests/eventbus/test_eventbus_subscribe.py tests/eventbus/test_eventbus_slow_consumer.py tests/eventbus/test_eventbus_app_isolation.py tests/mcp_servers/git/test_mcp_git.py -n logical -q` repeated, then the ten full parallel runs of AC-1 (the Issue's Testing Expectations).
- Shared-state neighbors (`REQ-001`): `tests/eventbus/test_eventbus_route_helpers_metrics.py` (registration interop) and `tests/eventbus/test_eventbus_health.py` (healthy- and degraded-status assertions) run unmodified as the anchor set for the reset fixture (AC-3).
- Determinism probe (`REQ-003`): `test_check_repo_path_equivalence` run several times reports the same example sequence under `derandomize=True` (no new test file; scratch check).

## Documentation Impact
N/A: the change is tests-only; no `docs/*.md` documents the test fixtures or the Hypothesis settings of this test, and the health endpoint behavior the docs describe is unchanged (the Issue's Documentation Impact is None).

## Assumptions
- pytest instantiates autouse fixtures before the non-autouse fixtures a test requests: a scratch two-fixture probe asserted the order `reset`, `client`, `test` (checked in Step 3), so the fresh collectors are in place before a test's `client` fixture opens the app and its lifespan queries enter the new histograms.
- Re-registering a fresh collector under the same metric name after unregistering succeeds in the default registry; the repository already does this unregister-and-re-register dance in `tests/eventbus/test_eventbus_route_helpers_metrics.py` (line 116 loop plus the conftest helper) and the scratch probe completed it (checked in Step 2).
- Hypothesis's `deadline` is a per-example scheduling guard, not an assertion about the code under test, so `deadline=None` does not weaken what the property test checks (`REQ-005`).
- The eventbus test configs are `tmp_path`-based (e.g. `test_eventbus_subscribe.py` `client` fixture, lines 24-40), so the fix keeps tests away from `/opt/llm` (checked in Step 3).
- On an otherwise idle host the averages sit two orders of magnitude below the health thresholds: the calibration run under 4 CPU spinners measured `lock_wait` avg ≤ 1.6e-4 and `query_dur` avg ≤ 7.1e-4 per worker against thresholds 1e-2 and 5e-2 (checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | Whether the 2026-12-18 Run 1 503 responses actually carried `lock_wait_high`/`query_duration_high`: the failure bodies were never captured, only the status codes | The `degraded_reasons` of the historical failures | Attribute by elimination, then confirm empirically: reading `health_route.py` (checked in Step 3) shows the two averages are the only 503 triggers fed by process-global state; every other trigger derives from the per-test app. If any 503 reappears during the AC-1 loops, capture the body with a scratch diagnostic plugin and reclassify before extending the fix | False |
| UNK-02 | Whether the health endpoint's averaging design (averages since process start, so slow samples never decay in a long-running production process) is a product defect worth its own Issue | An owner decision; the tests pass with the design unchanged | Out of scope here (the Issue allows production changes only when a test exposes a real defect; the flake fix stands independently). Recommended: file a separate Issue through `issue-creator` if the owner agrees the design deserves review | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/eventbus/conftest.py` | Modify | Medium: one autouse fixture changes the metric starting state of every test in `tests/eventbus/` (~700 tests) | N/A | N/A | not applicable (`tests/` is not deployed) |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Low: decorator on one property test | N/A | N/A | not applicable (not deployed) |

## Design
- Root cause per test (`REQ-004`, established Step 2): the three eventbus tests fail because `_db_lock_wait_time`/`_db_query_duration` are process-global `Histogram`s whose averages `health_route.py` compares against the 0.01 s / 0.05 s thresholds; every `run_with_db_lock` call on the worker feeds them, including the `/health` read itself. The git test fails only through Hypothesis scheduling guards: no property divergence (400000-sample fuzz, 0 hits), no stored counterexample, default deadline 200 ms with `too_slow` enforced.
- Fixture contract (`REQ-001`): for each of the three collector attributes, unregister the current object from the default `REGISTRY` when registered, construct a fresh `Histogram`/`Counter` with the same metric name and documentation (the strings of `route_helpers.py` lines 18-29), register it, then `setattr` the fresh object on both `eventbus.route_helpers` and `eventbus.health_route`. Both modules must be rebound: `health_route.py` imported the names directly (lines 23-185 use), while `run_with_db_lock` resolves `route_helpers` module globals at call time and follows automatically.
- Rejected alternatives: same-object `Histogram.clear()` (a scratch probe shows samples unchanged after `clear()` in this pinned prometheus-client — it cannot reset the averages, checked in Step 3); rebinding only `route_helpers` (the scratch probe restored 200 only after `health_route` was rebound too); session-scoped or module-scoped reset (contamination would still cross tests inside the scope); wiping the whole registry per test (breaks the registration flow `tests/eventbus/test_eventbus_route_helpers_metrics.py` relies on and discards unrelated collectors); patching the health thresholds inside the tests (weakens what the assertions check, forbidden by `REQ-005`).
- Interop with the metrics module (`REQ-001`): `tests/eventbus/test_eventbus_route_helpers_metrics.py` unregisters every collector in its fixture and calls `_ensure_route_helpers_metrics_registered()` inside tests; both remain compatible because the helper re-registers whatever the `route_helpers` attributes currently hold, and the new autouse fixture re-establishes fresh objects at the start of every following test. The helper stays unchanged.
- Consumer scan: not affected: no persisted schema, public API, shared constant, symbol removal, or rename; the `scripts/` consumers of the three names are `route_helpers.py` and `health_route.py` only, and `health_route` is part of the rebind contract (checked in Step 3).
- Predictable fallout check (checked in Step 3): module size: not affected: both targets are under `tests/`, and the 32768 B gate rows cover `scripts/` and `tools/`; skill size: not affected: no covered instruction file gains text; pinned counts: not affected: no test pins the fixture inventory of `tests/eventbus/conftest.py` or a count of registered collectors, and `tests/deploy/test_setup_services_eventbus.py` uses `lock_wait_high`/`query_duration_high` only as mock JSON text without importing the collectors; tool inventory: not affected: no `tools/*.py` added or removed; generated blocks: not affected: no generated-reference domain is touched.
- Validation baseline: N/A: both targets are under `tests/`, so the `radon cc`/`vulture`/`bandit` baselines (scoped to `scripts/`/`tools/` targets) do not apply; the diff-cover baseline is `N/A: no scripts/ change` (`rules/toolchain.md` section 7).
- Verification context recorded with the Issue claims (`REQ-004`): local reproduction attempts found none (three filtered full parallel runs under 4 CPU spinners, the two-file eventbus pair ×3 under load, the git test ×8 under load and ×4 idle, and a heavy-module health canary all green), and CI shows no test failures in the 10 most recent runs (all eight red runs failed the `lint` job's `ruff-format` hook; the newest run is green) — consistent with intermittent flakes and with attributing Run 1 to transient host contention (parallel sessions were active on 2026-12-18). The fix removes the mechanism deterministically rather than relying on reproducing it.
- Path A classification (recorded in Step 3, reconfirmed in Step 5): 2 target rows, no public or runtime-facing interface change, no schema change.

## Implementation steps
1. **Phase 1: eventbus metric reset fixture**
   - [ ] In `tests/eventbus/conftest.py`, add the autouse `_reset_db_health_metrics` fixture per the Design contract (unregister, register fresh, rebind in `eventbus.route_helpers` and `eventbus.health_route`), keeping `_ensure_route_helpers_metrics_registered` and the other fixtures unchanged, then run `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` (`REQ-001`, `REQ-002`, `REQ-005`; `tests/eventbus/conftest.py`)
2. **Phase 2: git property test settings**
   - [ ] In `tests/mcp_servers/git/test_mcp_git.py`, add `settings` to the hypothesis import and decorate `test_check_repo_path_equivalence` with `@settings(deadline=None, derandomize=True)`, leaving strategies and body unchanged, then run `uv run pytest tests/mcp_servers/git/test_mcp_git.py -q` several times and confirm the same example sequence and a green result (`REQ-003`, `REQ-005`; `tests/mcp_servers/git/test_mcp_git.py`)
3. **Phase 3: Verification**
   - [ ] Run the AC-2 scratch mutation probes, the AC-3 and AC-4 commands, and the ten filtered full parallel runs of AC-1; confirm `git diff --name-only` lists exactly the two target files; write the per-test root causes of `REQ-004` into the commit message. No deploy step: no `scripts/`, `config/`, or deployment file changes (`REQ-002`, `REQ-004`, `REQ-005`; `tests/eventbus/conftest.py`, `tests/mcp_servers/git/test_mcp_git.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/eventbus/conftest.py` | Regression (eventbus package, serial and parallel) | `uv run pytest tests/eventbus -q`; `uv run pytest tests/eventbus -n logical -q` | all pass; `tests/eventbus/test_eventbus_route_helpers_metrics.py` and `tests/eventbus/test_eventbus_health.py` green in both modes (AC-3) |
| `tests/eventbus/conftest.py` | AC loop | `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" -n logical -q` run ten consecutive times on an otherwise idle host | none of `test_health_ok`, `test_health_reports_slow_consumer_count`, `test_two_clients_different_db`, `test_check_repo_path_equivalence` fails (AC-1) |
| `tests/eventbus/conftest.py` | Mutation (scratch probe, kept outside the repository) | inject slow samples after the reset fixture, then read `/health` in a scratch test asserting 200 | 503 with `lock_wait_high` or `query_duration_high` and the scratch test fails: the threshold still detects real slowness (AC-2) |
| `tests/mcp_servers/git/test_mcp_git.py` | Regression + determinism | `uv run pytest tests/mcp_servers/git/test_mcp_git.py -q` repeated ≥3 times | all pass with the same generated example sequence under `derandomize=True` (AC-4) |
| `tests/mcp_servers/git/test_mcp_git.py` | Mutation (scratch copy, not the repository file) | temporarily diverge `new_impl` and run the property test | the test falsifies and stores a counterexample (AC-2) |
| both | Static | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy` on the two target files | no findings (AC-4) |
| both | Diff scope | `git diff --name-only` after implementation | exactly `tests/eventbus/conftest.py` and `tests/mcp_servers/git/test_mcp_git.py`; nothing under `scripts/` (AC-4, `REQ-005`) |

## Risks
- **Risk**: the reset fixture collides with the unregister/re-register dance in `tests/eventbus/test_eventbus_route_helpers_metrics.py` (duplicate metric-name registration or missing collectors) → **Mitigation**: the fixture unregisters before registering and runs before every test including that module's own; AC-3 runs that module in serial and parallel mode, and the unregistration pattern already exists in the repository today without duplicate-registration errors.
- **Risk**: under extreme CPU oversubscription even a single fresh worker's own `/health` read could wait on the DB lock past 10 ms and 503 with a clean histogram, which the reset cannot prevent → **Mitigation**: AC-1 runs ten times on an otherwise idle host; the calibration measured a ≥63× margin to both thresholds (Assumptions); if a 503 reappears, UNK-01's capture path distinguishes it from contamination before any further change.
- **Risk**: rebinding module attributes while a test holds an old collector reference makes a test read a stale object → **Mitigation**: the Step 3 scan found `health_route.py` as the only `scripts/` module importing the three names directly and every test-file import happens inside test bodies after the fixture ran (e.g. `tests/eventbus/test_eventbus_health.py` line 411); AC-2's probe (a) proves the threshold path stays observable end to end after the rebind.
- **Risk**: `derandomize=True` fixes the example sequence, so a future real divergence might evade 100 fixed examples that random draws could find → **Mitigation**: accepted trade-off recorded here; the Issue's Constraints demand determinism, and `max_examples` stays at the default 100 for the whole suite lifetime of the test.
- **Risk**: `deadline=None` removes a guard against a pathological slowdown of the property body → **Mitigation**: the body is pure string handling taking microseconds per example (fuzz measured 400000 evaluations in seconds); the guard only ever fired against scheduler noise, per the root-cause record (`REQ-004`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the autouse `_reset_db_health_metrics` fixture to `tests/eventbus/conftest.py` and run the eventbus package serial and parallel | Completed | — | 20261219-143254 | `REQ-001`, `REQ-002`, `REQ-005` procedure 20261219-120005_01 steps 1-2: tests/eventbus/conftest.py 87 -> 133 lines, autouse `_reset_db_health_metrics` added above `_reset_db_conn_state`; `pytest tests/eventbus -q` 739 passed and `pytest tests/eventbus -n logical -q` 739 passed (AC-3); ruff format/check and mypy clean on the file |
| 2 | Add `@settings(deadline=None, derandomize=True)` to `test_check_repo_path_equivalence` and re-run the git module | Completed | — | 20261219-143254 | `REQ-003`, `REQ-005` procedure 20261219-120005_02 steps 1-2: `settings` imported and `@settings(deadline=None, derandomize=True)` added after `@given`; `pytest tests/mcp_servers/git/test_mcp_git.py -q` three runs 46 passed each; settings introspection reports deadline=None, derandomize=True, max_examples=100, and two runs with isolated `HYPOTHESIS_STORAGE_DIRECTORY` give identical hypothesis statistics (100 passing, 16 invalid) |
| 3 | Run the mutation probes, static checks, diff-scope check, and the ten filtered full parallel runs; record root causes in the commit message | Completed | 20261219-143254 | 20261219-153329 | `REQ-002`, `REQ-004`, `REQ-005` AC-2 mutation probes complete (spec /tmp/opencode/testflaky002_ac2_mutations.json through tools/check_procedure_mutations.py, plus a scratch capture runner that prints the failure evidence): injecting 1.0 s samples into the rebound collectors falsifies `test_health_ok` with 503, and a gross `new_impl` divergence falsifies `test_check_repo_path_equivalence` with the counterexample `('', ['0'])`, while two prefix-semantics mutations survive 100 derandomized examples, a recorded limit of what `st.text()` strategies discriminate; each probe restores its file. AC-1: ten consecutive filtered full parallel runs of `uv run pytest tests/ -n logical -q -m 'not integration and not production_paths_allowed and not repo_scan'` (driver /tmp/opencode/ac1_ten_runs.sh, log /tmp/opencode/ac1_ten_runs.log) are all green: each run 20160 passed 1 skipped, no FAILED or ERROR line, identical collected counts, so `test_health_ok`, `test_health_reports_slow_consumer_count`, `test_two_clients_different_db` and `test_check_repo_path_equivalence` pass in every run. AC-3 and AC-4 commands and the static checks are recorded by the two procedure documents. Diff scope: `git diff --name-only -- tests/` lists exactly the two target test files and no `scripts/` or `config/` file changed (`REQ-005`); the batch's other changed files belong to the stale002 and wfload001 wording plans. Coverage gate: `diff-cover coverage.xml --compare-branch=master --fail-under=90` reports no lines with coverage information (exit 0), consistent with no `scripts/` change. Root causes per test go into the implementation commit message (AC-5). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-120005_01_tests_eventbus_conftest.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261219-120005_02_tests_mcp_servers_git_test_mcp_git.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261218-151610_testflaky002_parallel-run-flakes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-092618
- **Evidence revision**: 988211d88ce78e311d5b574eb6c16e4b62701f89
- **Related target files**: `tests/eventbus/conftest.py`, `tests/mcp_servers/git/test_mcp_git.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Implementation Intent` and `Required Changes` item 2; the Step 2 contamination probe and reset probe | `tests/eventbus/conftest.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_slow_consumer.py`, `tests/eventbus/test_eventbus_app_isolation.py`, `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Constraints` (MUST NOT weaken an assertion) and `Acceptance Criteria` item 1 | `tests/eventbus/conftest.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_slow_consumer.py`, `tests/eventbus/test_eventbus_app_isolation.py`, `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py` | Explicit in issue |
| REQ-005 | Issue `Constraints` (no weakened assertion, no skip/xfail, tests must not touch `/opt/llm`) | `tests/eventbus/conftest.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/eventbus/test_eventbus_subscribe.py`, `tests/eventbus/test_eventbus_slow_consumer.py`, `tests/eventbus/test_eventbus_app_isolation.py`, `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` item 2; Step 2 evidence: 400000-sample fuzz with 0 divergences, no stored counterexample, `settings.default` deadline 200 ms with `too_slow` enforced | `tests/mcp_servers/git/test_mcp_git.py` | 2, 3 | AC-1, AC-2, AC-4 | `tests/mcp_servers/git/test_mcp_git.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Constraints` (no weakened assertion, no skip/xfail, tests must not touch `/opt/llm`) | `tests/mcp_servers/git/test_mcp_git.py` | 2, 3 | AC-1, AC-2, AC-4 | `tests/mcp_servers/git/test_mcp_git.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` item 3 (record the root cause per test) | N/A: verification only, no file row | 3 | AC-5 | AC-5 commit-message check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-120005 -->
