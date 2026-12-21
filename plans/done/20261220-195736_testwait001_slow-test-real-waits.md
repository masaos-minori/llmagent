## Goal
- Shorten the real waits and bulk HTTP work in the slowest deploy and eventbus tests (integer `LLM_HEALTH_INTERVAL=0` at the polled-failure gate sites; a small `replay_batch_size` in the two keyset/boundary subscribe tests), and record a keep-with-reason decision for every other candidate, so the serial `tests/deploy` + `tests/eventbus/test_eventbus_subscribe_transition.py` run measurably speeds up without weakening any assertion.

## Priority
Low

## Scope
- **In-Scope**: the seven candidate tests named in the Issue's Background, each with a recorded shorten/keep decision; the wait-value changes in `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_setup_services_eventbus.py` and `tests/eventbus/test_eventbus_subscribe_transition.py`; the before/after serial re-measurement and the baseline comparison.
- **Out-of-Scope**: changing `deploy/setup_services.sh` or `scripts/eventbus/config.py` (Issue Out of Scope); `tests/agent/test_orchestrator.py` edits (all four candidates are kept, see Design); xdist options, collection time, and the 235 other sleep calls in 72 test files; the serial-measurement guidance row (Plan `testdur001`, `plans/20261220-194523_testdur001_serial-test-duration-measurement.md`).
- **Dependencies**: Related Plan `testdur001` (same evidence base; no file overlap: it edits `rules/toolchain.md` only). Related Issue `20261220-110414_ebhealth001_eventbus-health-flaky.md` is closed (its Plan is Completed in `plans/done/20261220-151913_ebhealth001_...`); file-overlap check against it in Step 3 found its targets are `tests/eventbus/conftest.py`, `test_eventbus_health.py` and verify-only files, none of this Plan's targets.

## Background
- Issue baseline (2026-12-20, serial `-n 0 --durations`): `tests/deploy` plus `tests/eventbus/test_eventbus_subscribe_transition.py` measured 70 tests in 61.7 s, slowest 5.28 s / 5.22 s / 4.80 s / 4.70 s / 3.16-3.25 s / 2.67 s.
- Re-measured this cycle (Step 3): the same scope is 70 passed in 49.82 s; top call durations 4.51 s (`test_setup_services_connection_failure_aborts`), 3.70 s (`test_setup_services_healthy_start_passes`), 3.58 s each (`test_keyset_pagination_no_duplicate_at_boundary`, `test_live_path_catches_events_after_replay`), 3.03 s (`test_gate_embed_llm_down_strict_aborts`). The Issue's numbers are the same tests with machine-load drift; both are recorded, and this Plan's before/after pair is taken in one cycle (Risk recorded).
- `deploy/setup_services.sh` gate loops (checked in Step 3; line cites re-confirmed 20261221 at HEAD eda5f2b7d): the LLM gate sleeps once after every failed attempt inside the retry loop (`:146-161`), so a down service costs `LLM_HEALTH_RETRIES` sleeps (2 in the llm-gate tests); the EventBus gate sleeps only on the connection-failure (`000`) branch and continues (`:247-252`), while a definitive bad body aborts immediately with no sleep (`:256-262`), and a dead child aborts via the `kill -0` check (`:240-244`).
- `tests/deploy/test_setup_services_llm_gate.py` sets `LLM_HEALTH_RETRIES=2`, `LLM_HEALTH_INTERVAL=1` for all six tests (`:101-102`); healthy stubs pass on attempt 1 with zero sleeps, the three down-service tests each burn 2 sleeps.
- `tests/deploy/test_setup_services_eventbus.py` sets `LLM_HEALTH_INTERVAL=1` with default `retries=15` (`:141`, `:158-159`); `test_setup_services_connection_failure_aborts` uses `retries=3` (`:241`) and burns 3 sleeps while nothing listens.
- `tests/eventbus/test_eventbus_subscribe_transition.py` reads `cfg.replay_batch_size` (`:124`, `:162`), which defaults to 1000 (`scripts/eventbus/config.py:104`, pinned by `tests/eventbus/test_eventbus_config.py:394`); `test_keyset_pagination_no_duplicate_at_boundary` therefore issues 1001 real `/publish` POSTs (`:127-130`) and `test_live_path_catches_events_after_replay` 1000 (`:165-168`). Their multi-second cost is this bulk HTTP work, not an idle wait: `sse_idle_timeout=1.0` is already the config minimum (`scripts/eventbus/config.py:227`), and the autouse `_fast_sse_poll` fixture already shortens the SSE poll tick to 0.1 s for every `tests/eventbus` test (`tests/eventbus/conftest.py:139-148`).
- `tests/agent/test_orchestrator.py` has exactly four `await asyncio.sleep(1.2)` sites (`:478`, `:571`, `:1129`, `:3481`; re-confirmed 20261221 at HEAD eda5f2b7d, shifted by one line by remote commit 9f687a55e), all against `timeout_sec=1` stage definitions: they belong to `test_handle_turn_returns_normally_on_genuine_asyncio_wait_for_timeout` (`:437`), `test_handle_turn_does_not_raise_on_real_asyncio_wait_for_timeout` (`:532`), `test_llm_stage_still_bounded_by_timeout` (`:1091`) and `test_execute_stage_timeout_halts` (`:3477`).

## Problem
- The polled-failure gate tests burn 2-3 s each in `sleep 1` loops whose assertions (exit code, `[FATAL]`/`[WARN]`/`000` strings) do not depend on the interval; the two boundary subscribe tests burn ~3.5 s each publishing 1000+ events at the default replay batch size. The rest of the named cost is genuine real-time behavior that must stay real.

## Reason for Change
- Each full-suite run (once per release unit) pays this cost; the Issue bounds the expected gain at a few seconds and demands low risk.

## Implementation Intent
- Per the Issue: read each test body and the code path it drives first (done in Step 3, results in Design), shorten only waits whose assertions are length-independent, keep at least one real test per real-time path, and leave a recorded reason wherever a wait stays.

## Requirements
- `REQ-001`: Record in this Plan a shorten/keep decision with reason for every candidate test named in the Issue's Background (Design section carries the table; the Implementation steps apply the shorten decisions).
- `REQ-002`: Shorten the polled-failure waits with integer values only: `LLM_HEALTH_INTERVAL` `"1"` -> `"0"` in `tests/deploy/test_setup_services_llm_gate.py::_run_setup` (affects only the retry-loop sleeps; healthy tests have none), and an interval argument in `tests/deploy/test_setup_services_eventbus.py::_run_setup` (default stays `1`) passed as `0` only by `test_setup_services_connection_failure_aborts` and, if its measured gain reaches 1 s, `test_setup_services_process_exit_aborts`. Fractional intervals are not used (Issue Constraint: the script's `$((LLM_HEALTH_RETRIES * LLM_HEALTH_INTERVAL))` message arithmetic).
- `REQ-003`: Shorten the two boundary subscribe tests by lowering `replay_batch_size` in-test (via `object.__setattr__` on the per-test app config, the `tests/eventbus/test_eventbus_subscribe.py:428-431` precedent) so each still forces exactly two replay batches with a small event count; assertions unchanged.
- `REQ-004`: Keep unchanged, with recorded reasons: the four genuine-timeout orchestrator tests, `test_setup_services_healthy_start_passes` and the eventbus tests whose gate aborts with no sleep (Design table). No assertion weakened, no test removed.
- `REQ-005`: Re-measure serially before and after (`-n 0 --durations`) over `tests/deploy` and `tests/eventbus/test_eventbus_subscribe_transition.py` and record both totals in the Execution Status notes; the after total must be lower by a recorded amount.
- `REQ-006`: The default selection fails the same tests as the `tools/compare_test_baseline.py` baseline; no new failure.
- `REQ-007`: `ruff format`, `ruff check`, `mypy` on the changed test files and `uv run python tools/check_test_taxonomy.py` clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | Modify `_run_setup` env value `LLM_HEALTH_INTERVAL` from `"1"` to `"0"` | The LLM gate loop sleeps once per failed attempt, so the three down-service tests burn 2 real seconds each while asserting only exit code and message strings | REQ-001, REQ-002; AC-1, AC-2, AC-4 | `:101-102` set `RETRIES=2`/`INTERVAL=1`; `deploy/setup_services.sh:146-161` sleeps after every failed attempt; assertions `:139-141`, `:151-152`, `:162-163` check codes/strings only (checked in Step 3) | `tests/deploy/test_setup_services_llm_gate.py` | Verified |
| `tests/deploy/test_setup_services_eventbus.py` | Add an `interval` keyword (default `1`) to `_run_setup` and pass `0` from `test_setup_services_connection_failure_aborts`; `test_setup_services_process_exit_aborts` gets `0` only if its measured gain is at least 1 s | The EventBus gate sleeps 1 s per connection-failure poll; the retried-`000` test burns 3 s asserting only returncode, `[FATAL] Event Bus`, and `000` in stdout | REQ-001, REQ-002; AC-1, AC-2, AC-4 | `:141` `retries: int = 15`, `:158-159` `INTERVAL=1`, `:241` `retries=3`; `deploy/setup_services.sh:247-252` sleeps only on the `000` branch (check `:250`, sleep `:252`), `:256-262` aborts a definitive bad body with no sleep; assertions `:242-245` (checked in Step 3, re-confirmed 20261221) | `tests/deploy/test_setup_services_eventbus.py` | Verified |
| `tests/eventbus/test_eventbus_subscribe_transition.py` | Modify `test_keyset_pagination_no_duplicate_at_boundary` and `test_live_path_catches_events_after_replay`: set a small `replay_batch_size` on the per-test config before publishing | Both read `cfg.replay_batch_size` (default 1000) and publish `batch_size` or `batch_size + 1` real POSTs; a small value keeps the two-batch boundary semantics and removes ~1000 HTTP round-trips each | REQ-001, REQ-003; AC-1, AC-2, AC-4 | `:124` and `:162` read `cfg.replay_batch_size`; `:127-130` and `:165-168` publish `batch_size (+1)` events; default 1000 at `scripts/eventbus/config.py:104`; in-test `object.__setattr__` precedent at `tests/eventbus/test_eventbus_subscribe.py:428-431` (checked in Step 3) | `tests/eventbus/test_eventbus_subscribe_transition.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/setup_services.sh` | Read-only (Issue Out of Scope): gate loop sleep placement, the `000`-only retry branch, the immediate-abort branch, and the message arithmetic that forbids fractional intervals | REQ-002 (rows 1-2) |
| `scripts/eventbus/config.py` | Read-only: `replay_batch_size` floor (`:194-196`), `sse_idle_timeout >= 1.0` (`:227-229`) and the idle-vs-heartbeat cross-validation (`:232-236`) that bound what a test may set | REQ-003 |
| `scripts/eventbus/subscribe_route.py` | Read-only: `SSE_POLL_INTERVAL_SEC = 1.0` with the "tests shorten it" comment (`:34-38`) and the poll/heartbeat/idle loop (`:211-275`) proving the SSE waits are already shortened | REQ-001 (keep decisions) |
| `tests/eventbus/conftest.py` | Read-only: autouse `_fast_sse_poll` (`:139-148`) already sets the poll tick to 0.1 s for these tests | REQ-001 (keyset/live analysis) |
| `tests/eventbus/test_eventbus_subscribe.py` | Read-only: `_set_replay_batch_size` (`:428-431`) and its use at `:491`, `:508` are the in-test precedent for REQ-003 | REQ-003 |
| `tests/eventbus/eventbus_helpers.py` | Read-only: `make_eventbus_client` (`:140-168`) builds a fresh per-test config (post-construction `object.__setattr__` for `sse_idle_timeout` at `:133-136`), so mutating that config does not leak across tests | REQ-003 |
| `tests/agent/test_orchestrator.py` | Read-only (kept unchanged): the four genuine-timeout tests at `:437`, `:532`, `:1091`, `:3477` with `asyncio.sleep(1.2)` against `timeout_sec=1` | REQ-001, REQ-004 |
| `scripts/agent/workflow/workflow_loader.py` | Read-only: `_require_int(stage["timeout_sec"], ..., 1)` (`:150`) and `StageDefinition.timeout_sec: int` (`scripts/agent/workflow/models.py:105`) are the 1 s integer floor behind the orchestrator keep decision | REQ-004 |
| `tools/compare_test_baseline.py` | Classifies the default-selection failures against the known-failure baseline for REQ-006 | REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-004): Every Background candidate has a recorded decision (shortened, or kept with a reason) in the Design table.
- `AC-2` (REQ-002, REQ-003): The shortened tests pass with their assertions unchanged except the injected wait/batch values (diff review of the changed sites).
- `AC-3` (REQ-005): The after serial run is faster than the before serial run of the same scope by a recorded amount, and the Issue's 61.7 s reference is beaten (the before run re-measured this cycle at 49.82 s already is; the recorded pair is before/after within this Plan).
- `AC-4` (REQ-006): `tools/compare_test_baseline.py` reports no new failure versus the known-failure baseline.
- `AC-5` (REQ-007): `ruff`, `mypy`, and `tools/check_test_taxonomy.py` are clean on the changed files.

## Tests
- Serial scoped runs before and after with durations: `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=10 -q` (REQ-005).
- Per-file serial runs of the three changed files (REQ-002, REQ-003).
- Full default selection once at the end with the baseline comparison: `uv run pytest --junitxml=/tmp/opencode/testwait001.xml` then `uv run python tools/compare_test_baseline.py /tmp/opencode/testwait001.xml` (REQ-006).
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the three changed files; `uv run python tools/check_test_taxonomy.py` (REQ-007).

## Documentation Impact
N/A: the Issue states no doc update is required; keep-with-reason records live in this Plan (Design table). `docs/` untouched.

## Assumptions
- The before/after serial pair is measured within this Plan at implementation time rather than reusing the Issue's 61.7 s figure, because the Step 3 re-measurement already shows the same scope at 49.82 s (machine-load drift); the Issue's figure is recorded as the filing-time value (Issue Acceptance Criteria "faster than 61.7 s" is evaluated against the before run recorded in this Plan's Execution Status).
- `sleep "0"` and `$((RETRIES * 0))` are safe under the script's `set -euo pipefail`: `sleep 0` exits 0 and the product is the integer 0 (script lines checked in Step 3; the tests never assert the `~Ns` figure).
- Mutating `replay_batch_size` on the per-test config does not leak: `make_eventbus_client` monkeypatches `load_config` so each test's lifespan builds a fresh config object (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The Issue's split between polling interval and process start-up in the 3-5 s deploy tests (Issue Unresolved Questions) | Before/after measurements | Resolved by the Plan itself: the interval-0 delta equals the polling share; Phase 3 records both totals and the per-file durations | False |
| UNK-02 | Whether `test_setup_services_process_exit_aborts` gains at least 1 s (its sleep is at most one 1 s poll before the `kill -0` abort) | Measured before/after durations for that test | Phase 3: pass `interval=0` for it only if the recorded gain reaches 1 s; otherwise revert the parameter on that test and record the reason (Issue AI Implementation Instruction threshold) | False |
| UNK-03 | Whether wall time improves measurably in the parallel run (Issue Unresolved Questions) | Parallel-run measurements out of this Plan's scope | Recorded as out of scope (Issue Out of Scope covers xdist and the parallel run); the serial gain is the acceptance measure | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | Modify | Low | 1 | High | not applicable (tests are not deployed) |
| `tests/deploy/test_setup_services_eventbus.py` | Modify | Low | 3 | High | not applicable (tests are not deployed) |
| `tests/eventbus/test_eventbus_subscribe_transition.py` | Modify | Low | 0 | High | not applicable (tests are not deployed) |

Path B classification: retained from the Issue's four listed areas (one, `tests/agent/test_orchestrator.py`, is verify-only with churn 14 in the last 30 days, reinforcing the keep decision; the other churn and bus-factor values above come from `git log --since=30.days` per file). Operational dependency inspection: not applicable (no MCP server, production DB, or port change; the tests bind ephemeral loopback ports only). Persisted schema check: N/A (no DDL). Diff-cover baseline (Step 5): N/A, no `scripts/` Python target (tests-only change).

## Design
Candidate decisions (REQ-001), per the Issue's "read the test body and the code path first" instruction:

| Candidate | Decision | Reason (from the code path) |
|---|---|---|
| `test_gate_agent_llm_down_aborts`, `test_gate_embed_llm_down_warns_and_continues`, `test_gate_embed_llm_down_strict_aborts` | Shorten: interval `"1"` -> `"0"` | The LLM loop (`deploy/setup_services.sh:146-161`) sleeps after each of the 2 failed attempts; assertions check returncode and `[FATAL]`/`[WARN]`/`agent-llm` strings, never the `~Ns` figure. Expected gain ~2 s each |
| `test_gate_both_healthy_passes`, `test_deployed_config_wins_over_checkout`, `test_checkout_config_used_when_deployed_absent` | Keep (interval change is a no-op for them) | Both stubs answer 200 on attempt 1, the loop breaks before any sleep; zero wait to shorten |
| `test_setup_services_connection_failure_aborts` | Shorten: `_run_setup(..., interval=0)` | Only the `000` branch retries with `sleep 1` (script `:247-252`); 3 polls x 1 s are pure wait; assertions `:242-245` check `returncode == 1`, `[FATAL] Event Bus`, `000` in the retry echo lines, and child death |
| `test_setup_services_status_not_ok_aborts`, `test_setup_services_malformed_body_aborts`, `test_setup_services_missing_liveness_field_aborts`, `test_setup_services_accepts_real_health_payload` | Keep | A definitive body (bad or good) is decided on the first poll with no sleep (script `:246-262`); there is no wait to shorten |
| `test_setup_services_healthy_start_passes` | Keep | The wait is real service start-up: the script spawns `python -m eventbus.app` and polls until it serves; interval 0 with `retries=15` would exhaust 15 instant polls before start-up and break the gate. 1 s is the smallest positive integer interval (Issue Constraint); the minimum positive integer is also the finest grace the script's arithmetic allows |
| `test_setup_services_process_exit_aborts` | Conditionally shorten (UNK-02) | At most one 1 s poll precedes the `kill -0` death check (script `:240-244`); the `[FATAL] Event Bus` prefix appears in both the "process exited" and the attempts-exhausted branches, so either branch satisfies the assertions. Apply `interval=0` only if Phase 3 measures a gain of at least 1 s |
| `test_keyset_pagination_no_duplicate_at_boundary`, `test_live_path_catches_events_after_replay` | Shorten: small in-test `replay_batch_size` (e.g. 5, well above the config floor 1) | Their cost is 1001 / 1000 real `/publish` POSTs at the default batch 1000 plus streaming them, not a clock wait (idle 1.0 is already the config minimum and the poll tick is already 0.1 s via `tests/eventbus/conftest.py:139-148`). A small batch preserves the exact semantics under test: `batch_size + 1` events forcing two batches (`:126` comment) and a fully-filled first batch (`:164` comment); assertions count delivered event ids only |
| `test_handle_turn_returns_normally_on_genuine_asyncio_wait_for_timeout` (`:437`), `test_handle_turn_does_not_raise_on_real_asyncio_wait_for_timeout` (`:532`), `test_llm_stage_still_bounded_by_timeout` (`:1091`), `test_execute_stage_timeout_halts` (`:3477`) | Keep all four | Each `asyncio.sleep(1.2)` must genuinely exceed its `timeout_sec=1` for the real `asyncio.wait_for` cancellation to fire; `StageDefinition.timeout_sec` is `int` (`scripts/agent/workflow/models.py:105`) with a production floor of 1 (`scripts/agent/workflow/workflow_loader.py:150`), so 1 s is the smallest legal stage timeout and the sleep margin cannot shrink by 1 s or more. The two `genuine`/`real`-named tests are the "at least one real test per real-time path" keepers per Issue Required Changes. Gain per candidate < 1 s -> unchanged per the Issue's AI Implementation Instruction |

Mechanics:
- Row 1: one literal change in `_run_setup` (`"LLM_HEALTH_INTERVAL": "0"`); no per-test parameter needed because no test in that file depends on a nonzero interval (the healthy tests never sleep).
- Row 2: `_run_setup(sb, health_url, retries: int = 15, interval: int = 1)` mirroring the existing `retries` keyword; `test_setup_services_connection_failure_aborts` passes `interval=0`; the other seven tests keep the default, preserving the start-up grace in `test_setup_services_healthy_start_passes`.
- Row 3: at the top of each of the two tests, after reading `cfg = eb_app.app.state.config`, `object.__setattr__(cfg, "replay_batch_size", 5)` before publishing (frozen-dataclass assignment precedent: `tests/eventbus/eventbus_helpers.py:136` and `tests/eventbus/test_eventbus_subscribe.py:428-431`); `batch_size = cfg.replay_batch_size` then drives the existing publish loop unchanged. The config is per-test (fresh lifespan), so no cross-test leak.
- No production file, config, or `addopts` change (Issue Out of Scope / Constraints).

## Implementation steps
1. **Phase 1: Deploy gate tests**
   - [ ] Set `LLM_HEALTH_INTERVAL` to `"0"` in `_run_setup` of `tests/deploy/test_setup_services_llm_gate.py` (Plan table row 1); run the file serially with `--durations` and record the before/after pair (REQ-001, REQ-002; `tests/deploy/test_setup_services_llm_gate.py`)
   - [ ] Add the `interval` keyword (default `1`) to `_run_setup` of `tests/deploy/test_setup_services_eventbus.py` (Plan table row 2) and pass `interval=0` from `test_setup_services_connection_failure_aborts`; run the file serially with `--durations`; decide `test_setup_services_process_exit_aborts` by the 1 s gain threshold (UNK-02) and record it (REQ-001, REQ-002; `tests/deploy/test_setup_services_eventbus.py`)
2. **Phase 2: Boundary subscribe tests**
   - [ ] Set `replay_batch_size` to a small value (5) in the two named tests of `tests/eventbus/test_eventbus_subscribe_transition.py` (Plan table row 3) via `object.__setattr__` on the per-test config; run the file serially with `--durations` and record the two tests' before/after durations (REQ-001, REQ-003; `tests/eventbus/test_eventbus_subscribe_transition.py`)
3. **Phase 3: Serial re-measurement, baseline comparison, static checks**
   - [ ] Run the combined scope `tests/deploy` plus `tests/eventbus/test_eventbus_subscribe_transition.py` serially with `--durations=10` before Phase 1 (baseline already re-measured this cycle at 49.82 s; re-take immediately before the edits) and after Phase 2; record both totals and the polling-versus-start-up breakdown (UNK-01) in the Execution Status notes (REQ-005; `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/eventbus/test_eventbus_subscribe_transition.py`)
   - [ ] Run the full default selection once and compare it with `tools/compare_test_baseline.py`; confirm no new failure. Run `ruff format`, `ruff check`, `mypy` on the three changed files and `uv run python tools/check_test_taxonomy.py` (REQ-006, REQ-007)
   - N/A deploy step: no `scripts/` or `config/` change, so the `skills/deploy/SKILL.md` hand-off does not apply.

### Release units
N/A: no release unit (each phase validates alone: the three files are independent and Phase 3 only runs checks)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | Integration, serial | `uv run pytest tests/deploy/test_setup_services_llm_gate.py -n 0 --durations=6 -q` (before and after) | All pass; the three down-service tests drop by about 2 s each |
| `tests/deploy/test_setup_services_eventbus.py` | Integration, serial | `uv run pytest tests/deploy/test_setup_services_eventbus.py -n 0 --durations=8 -q` (before and after) | All pass; `test_setup_services_connection_failure_aborts` drops by about 3 s; the healthy and immediate-abort tests do not regress |
| `tests/eventbus/test_eventbus_subscribe_transition.py` | Integration, serial | `uv run pytest tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=6 -q` (before and after) | All pass; the two named tests drop from about 3.5 s to well under 1 s; no cross-test config leak (the rest of the file does not slow down) |
| Combined scope (AC-3) | Integration, serial | `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=10 -q` (before and after, recorded in Execution Status) | After total materially below the before total (about 49.8 s), i.e. faster by a recorded amount; UNK-01 split recorded |
| Default selection (AC-4) | Integration | `uv run pytest --junitxml=/tmp/opencode/testwait001.xml` then `uv run python tools/compare_test_baseline.py /tmp/opencode/testwait001.xml` | No new failure versus the known-failure baseline |
| Three changed files | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/deploy/test_setup_services_llm_gate.py tests/deploy/test_setup_services_eventbus.py tests/eventbus/test_eventbus_subscribe_transition.py` | Clean (mypy invoked explicitly, per `rules/coding.md` mypy note for non-`tests/eventbus` test dirs) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |

## Risks
- **Risk**: interval 0 applied where a test needs start-up grace would fail the healthy-start gate → **Mitigation**: row 2 keeps the default `interval=1` for every test except `test_setup_services_connection_failure_aborts` (and conditionally `test_setup_services_process_exit_aborts`, whose gate aborts on a dead child or exhausted attempts either way); the Design table records which sites never sleep.
- **Risk**: lowering `replay_batch_size` changes the scale exercised by the boundary tests → **Mitigation**: the semantics under test are "two batches at the boundary", preserved exactly at size 5 (`batch_size + 1` events), and `tests/eventbus/test_eventbus_subscribe.py:491`, `:508` already exercise the same code at sizes 2-20; assertions (id sets, counts, disjointness) are unchanged.
- **Risk**: mutating the app config object could leak into later eventbus tests → **Mitigation**: `make_eventbus_client` builds a fresh config per test through a monkeypatched `load_config` (`tests/eventbus/eventbus_helpers.py:167`), so the mutation lives only in that test's app instance; Validation row 3 re-runs the whole file to show no other test slows or fails.
- **Risk**: measurement drift (Issue 61.7 s vs this cycle's 49.82 s) makes the gain hard to read → **Mitigation**: the before and after runs are taken back-to-back in the same implementation session (Phase 3) and both recorded; the Issue figure is kept only as filing-time context.
- **Risk**: baseline drift from parallel sessions touching eventbus tests → **Mitigation**: Phase 3 classifies through `tools/compare_test_baseline.py`; any new failure outside the known-failure set is investigated before finishing, and the attempt-limit/rollback directives of `AGENTS.md` apply to any revert.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Deploy gate tests: interval 0 in llm_gate; interval keyword + conditional shorten in eventbus deploy tests | Completed | — | 20261221-181208 |  |
| 2 | Boundary subscribe tests: small replay_batch_size in the two named tests | Completed | — | 20261221-181208 |  |
| 3 | Serial re-measurement (before/after), baseline comparison, static checks | Completed | — | 20261221-181208 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-100522_01_tests_deploy_test_setup_services_llm_gate.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-100522_02_tests_deploy_test_setup_services_eventbus.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-100522_03_tests_eventbus_test_eventbus_subscribe_transition.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-121041_testwait001_slow-test-real-waits.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-195736
- **Evidence revision**: 21177372e17f847d3f5458947cfd00092381572f
- **Related target files**: `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/eventbus/test_eventbus_subscribe_transition.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background, Required Changes ("record whether the wait can be shortened, and why or why not") | `tests/deploy/test_setup_services_llm_gate.py` | 1, 3 | AC-1, AC-2 | Validation plan row 1 | Explicit in issue |
| REQ-002 | Implementation Intent ("Deploy gate tests: set LLM_HEALTH_INTERVAL to an integer 0"), Constraints (integer-only) | `tests/deploy/test_setup_services_llm_gate.py` | 1, 3 | AC-2 | Validation plan row 1 | Explicit in issue |
| REQ-001 | Background, Required Changes | `tests/deploy/test_setup_services_eventbus.py` | 1, 3 | AC-1, AC-2 | Validation plan row 2 | Explicit in issue |
| REQ-002 | Implementation Intent, Constraints (integer-only) | `tests/deploy/test_setup_services_eventbus.py` | 1, 3 | AC-2 | Validation plan row 2 | Explicit in issue |
| REQ-001 | Background, Required Changes | `tests/eventbus/test_eventbus_subscribe_transition.py` | 2, 3 | AC-1, AC-2 | Validation plan row 3 | Explicit in issue |
| REQ-003 | Implementation Intent ("pass the smallest value the configuration allows") | `tests/eventbus/test_eventbus_subscribe_transition.py` | 2, 3 | AC-2 | Validation plan row 3 | Explicit in issue |
| REQ-004 | Required Changes ("Keep at least one test per real-time path ... leave a recorded reason"), Constraints ("Must not weaken an assertion") | N/A: verification only, no file row | — | AC-1 | Design candidate table (keep rows) | Explicit in issue |
| REQ-005 | Required Changes ("Re-measure serially after the change and record the before/after times"), Acceptance Criteria | N/A: verification only, no file row | 3 | AC-3 | Validation plan rows 1-4 | Explicit in issue |
| REQ-006 | Acceptance Criteria ("fails the same tests as before ... no new failure") | N/A: verification only, no file row | 3 | AC-4 | Validation plan row 5 | Explicit in issue |
| REQ-007 | Testing Expectations ("ruff, mypy ... check_test_taxonomy") | N/A: verification only, no file row | 3 | AC-5 | Validation plan rows 6-7 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-100522 -->
