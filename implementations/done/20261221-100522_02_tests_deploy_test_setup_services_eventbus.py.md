## Goal
- Add an integer `interval` keyword (default `1`) to `_run_setup` in `tests/deploy/test_setup_services_eventbus.py` and pass `interval=0` from `test_setup_services_connection_failure_aborts` (removing its 3 s of polled-failure wait); decide `test_setup_services_process_exit_aborts` by the Plan's 1 s measured-gain threshold (UNK-02), keeping every other test on the default (REQ-002; Plan Design row 2).

## Scope
**Release unit**: N/A: no release unit (each phase validates alone)

## Assumptions
- The EventBus gate sleeps only on the connection-failure (`000`) branch (`deploy/setup_services.sh:247-252`, check `:250`, sleep `:252`); a definitive bad body aborts with no sleep (`:256-262`), so only the retried-`000` test has wait to remove (Plan row 2 evidence, re-confirmed 20261221).
- `test_setup_services_healthy_start_passes` (`tests/deploy/test_setup_services_eventbus.py:272`) needs the real start-up grace and must keep `interval=1` (Plan Design keep row: interval 0 would exhaust 15 instant polls before the service serves).

## Design decisions
- `interval: int = 1` mirrors the existing `retries: int = 15` keyword shape (`tests/deploy/test_setup_services_eventbus.py:141`), so the seven non-shortened call sites are untouched (Plan Mechanics row 2).
- The integer-only rule from the file's own comment (`:143-144`, bash arithmetic under `set -euo pipefail`) constrains values to integers; `str(interval)` keeps the env value string-typed like today (REQ-002).

## Alternatives considered
- Changing the `_run_setup` default to `0` and opting tests in: rejected — it silently strips the start-up grace from `test_setup_services_healthy_start_passes` and the conditional test (Plan Risks row 1 mitigation).

## Implementation
### Target file
`tests/deploy/test_setup_services_eventbus.py`

### Procedure
1. Before editing, run the file serially and record the per-test durations: `uv run pytest tests/deploy/test_setup_services_eventbus.py -n 0 --durations=8 -q`.
2. Change the `_run_setup` signature (`:140-142`) to `def _run_setup(sb: pathlib.Path, health_url: str, retries: int = 15, interval: int = 1) -> subprocess.CompletedProcess[str]:` and the env entry at `:159` to `"LLM_HEALTH_INTERVAL": str(interval),` (the `:143-144` integer comment stays).
3. At the call site in `test_setup_services_connection_failure_aborts` (`def :237`; `_run_setup(..., retries=3)` at `:241`), add `interval=0`.
4. Leave `test_setup_services_process_exit_aborts` (`def :220`) on the default for now; after the Plan's Phase 3 combined after-run, add `interval=0` to it only if its measured gain reaches 1 s (UNK-02), and record the decision plus the before/after durations in this document's Execution Status notes.
5. Re-run step 1's command and record the after durations.

### Method
- `test_setup_services_connection_failure_aborts` points the health URL at an unreachable port, so every poll yields `000` and sleeps 1 s: 3 polls x 1 s (retries=3) are pure wait; `interval=0` removes ~3 s while its assertions (`:242-245`: `returncode == 1`, `[FATAL] Event Bus`, `000` in stdout, no READY line) stay byte-identical.
- `test_setup_services_process_exit_aborts` (malformed mock) reaches the `kill -0` death check (script `:240-244`) after at most one 1 s poll; the `[FATAL] Event Bus` prefix appears in both the process-exit and attempts-exhausted branches, so the assertions pass either way — hence the measured threshold decides (UNK-02).

### Details
- No change to the other `_run_setup` call sites: the default keeps `retries=15`/`interval=1` behavior byte-identical for them.
- The Plan's Design table keeps `test_setup_services_status_not_ok_aborts` (`:256`), `test_setup_services_malformed_body_aborts` (`:313`), `test_setup_services_missing_liveness_field_aborts` (`:317`), and `test_setup_services_accepts_real_health_payload` (`:321`) unchanged: a definitive body is decided on the first poll with no sleep.

## Compatibility considerations
- No production change: `deploy/setup_services.sh` untouched (Issue Out of Scope); the script's message arithmetic keeps receiving an integer.
- The conditional step 4 keeps the Plan's phases valid if skipped: the Plan accepts keeping this test with the recorded gain figure either way (UNK-02 resolution path).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit; the conditional step 4 can be reverted alone by removing the `interval=0` argument and recording the reason.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/deploy/test_setup_services_eventbus.py` | Integration, serial | `uv run pytest tests/deploy/test_setup_services_eventbus.py -n 0 --durations=8 -q` (before and after) | All pass; `test_setup_services_connection_failure_aborts` drops by about 3 s; the healthy and immediate-abort tests do not regress |
| `tests/deploy/test_setup_services_eventbus.py` | Conditional threshold (UNK-02) | Per-test durations for `test_setup_services_process_exit_aborts` from the before run and the Phase 3 combined after-run | Decision recorded with the measured pair; `interval=0` applied only if gain >= 1 s |
| `tests/deploy/test_setup_services_eventbus.py` | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/deploy/test_setup_services_eventbus.py` | Clean (mypy invoked explicitly per `rules/coding.md`) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |

## Completion criteria
- `_run_setup` carries the `interval` keyword with default `1`; `test_setup_services_connection_failure_aborts` passes with `interval=0` and shortened duration; `test_setup_services_process_exit_aborts` has a recorded keep/shorten decision with its measured pair; all seven tests in the file pass with unchanged assertions; no regression in the kept tests (AC-1, AC-2, AC-3 component).

## Out of Scope
- No change to `tests/deploy/test_setup_services_llm_gate.py` (procedure 01) or `tests/eventbus/test_eventbus_subscribe_transition.py` (procedure 03); no change to `deploy/setup_services.sh`.
- The combined-scope before/after measurement and the whole-Plan baseline comparison (REQ-005/REQ-006) are carried in procedure 03's Validation plan; the UNK-02 threshold uses procedure 03's after-run figures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Take the before per-file durations | Completed | 2026-12-21 | 2026-12-21 | Step 2 stale check clean; freshness exit 1 re-verified (archived source issue). Before: 7 passed in 17.24 s; `connection_failure_aborts` 4.52 s, `process_exit_aborts` 2.23 s, `healthy_start_passes` 3.85 s. 3b correction: the Validation-plan and Completion-criteria rows said "eight tests"; the file has seven (all named tests verified by def-line grep) — text corrected |
| 2 | Add the `interval` keyword and pass `interval=0` from `test_setup_services_connection_failure_aborts` | Completed | 2026-12-21 | 2026-12-21 | `interval: int = 1` added to the `_run_setup` signature; env entry now `str(interval)`; `interval=0` at the `retries=3` call site; integer comment untouched. Files: `tests/deploy/test_setup_services_eventbus.py` |
| 3 | Apply the UNK-02 threshold decision for `test_setup_services_process_exit_aborts` using the Phase 3 after-run figures; record the decision and measured pair | Completed | 2026-12-21 | 2026-12-21 | Decision: keep the default. Measured pair: 2.23 s at `interval=1` versus 1.53 s with a temporary `interval=0` (same file serial run) — gain 0.70 s < the 1 s threshold, so the `interval=0` argument was reverted and the test stays on the default with this recorded reason |
| 4 | Run the validation sequence: pytest this file, ruff format/check, mypy, `tools/check_test_taxonomy.py` | Completed | 2026-12-21 | 2026-12-21 | After file run: 7 passed in 12.92 s; `connection_failure_aborts` 1.02 s (was 4.52 s), kept tests unchanged (healthy 3.76, immediate aborts 1.51-1.52); ruff format reformatted 1 file (the lengthened call-site wrapping), ruff check clean; mypy clean; taxonomy no findings |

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
- **Requirement ID**: REQ-001 (candidate decisions), REQ-002 (integer interval shortening), REQ-005 (before/after measurement)
- **Source issue**: `issues/20261220-121041_testwait001_slow-test-real-waits.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-195736_testwait001_slow-test-real-waits.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-100522
- **Related target files**: `tests/deploy/test_setup_services_eventbus.py`
