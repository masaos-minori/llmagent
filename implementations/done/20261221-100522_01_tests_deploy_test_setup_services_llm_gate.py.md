## Goal
- Change the `_run_setup` env value `LLM_HEALTH_INTERVAL` from `"1"` to `"0"` in `tests/deploy/test_setup_services_llm_gate.py` so the three down-service gate tests stop burning 2 real seconds each on polled-failure sleeps, while every assertion stays unchanged (REQ-002, REQ-005; Plan Design row 1).

## Scope
**Release unit**: N/A: no release unit (each phase validates alone)

## Assumptions
- No test in this file depends on a nonzero interval: both healthy tests break the retry loop before any sleep, and the three down-service tests assert returncode and `[FATAL]`/`[WARN]`/`agent-llm` strings, never the `~Ns` figure in the abort message (Plan Design keep/shorten table).
- The script's `sleep "${LLM_HEALTH_INTERVAL}"` (`deploy/setup_services.sh:161`, inside the loop `:146-161`) accepts 0; integer-only values are preserved (REQ-002, Issue Constraint on the `$((LLM_HEALTH_RETRIES * LLM_HEALTH_INTERVAL))` message arithmetic).

## Design decisions
- Single literal change in the shared `_run_setup` env dict instead of a per-test parameter (Plan Mechanics row 1): the file's healthy tests never sleep, so one value serves all six tests.
- Before/after serial durations are taken with the Plan's scoped command so the gain is a recorded pair, not an estimate (REQ-005, AC-3).

## Alternatives considered
- Per-test `interval` keyword as in the eventbus file (Plan row 2): rejected here as unnecessary — no test in this file needs the start-up grace the keyword preserves (Plan Mechanics row 1).

## Implementation
### Target file
`tests/deploy/test_setup_services_llm_gate.py`

### Procedure
1. Before editing, run the file serially and record the three down-service durations: `uv run pytest tests/deploy/test_setup_services_llm_gate.py -n 0 --durations=6 -q`.
2. At `tests/deploy/test_setup_services_llm_gate.py:102` (the `"LLM_HEALTH_INTERVAL": "1"` entry in the `_run_setup` env dict; `"LLM_HEALTH_RETRIES": "2"` is the line above at `:101`), change the value to `"0"`.
3. Re-run the same command and record the after durations in this document's Execution Status notes.

### Method
- The gate loop (`deploy/setup_services.sh:150-161`) sleeps `LLM_HEALTH_INTERVAL` seconds only after a failed attempt, so `0` removes exactly the 2 s of wait from each of `test_gate_agent_llm_down_aborts` (`tests/deploy/test_setup_services_llm_gate.py:132`), `test_gate_embed_llm_down_warns_and_continues` (`:144`), and `test_gate_embed_llm_down_strict_aborts` (`:155`); the healthy `test_gate_both_healthy_passes` (`:118`) breaks at attempt 1 and is unaffected, as are the two config-precedence tests (`:166`, `:183`).

### Details
- One-character edit inside the env dict; no signature, fixture, or assertion change. Assertions at `:139-141`, `:151-152`, `:162-163` check codes/strings only (Plan row 1 evidence).
- The production default in the script (`LLM_HEALTH_INTERVAL="${LLM_HEALTH_INTERVAL:-5}"`, `deploy/setup_services.sh:101`) stays 5; only the test's env override changes.

## Compatibility considerations
- During these test runs the script's abort message prints `~0s` (`deploy/setup_services.sh:140`); no assertion reads that figure (Design table), so no test text depends on it.
- `deploy/setup_services.sh` itself is not touched (Issue Out of Scope).

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the one-line change.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | Integration, serial | `uv run pytest tests/deploy/test_setup_services_llm_gate.py -n 0 --durations=6 -q` (before and after) | All pass; the three down-service tests drop by about 2 s each |
| `tests/deploy/test_setup_services_llm_gate.py` | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/deploy/test_setup_services_llm_gate.py` | Clean (mypy invoked explicitly per `rules/coding.md`) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |

## Completion criteria
- The env dict carries `"0"`, all six tests pass, and the recorded before/after durations show each down-service test shortened by roughly 2 s with no assertion change (AC-2, AC-3 component, Design expected gain).

## Out of Scope
- No change to `deploy/setup_services.sh`, the eventbus files of Plans row 2/row 3, or `tests/agent/test_orchestrator.py` (all four orchestrator candidates are kept per the Plan Design table).
- The combined-scope before/after measurement and the whole-Plan baseline comparison (REQ-005/REQ-006) run once for the Plan; they are carried in procedure 03's Validation plan. The combined-scope before run must be taken before this procedure's step 2 edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Take the before serial durations for this file (also take the combined-scope before run before the edit, per Out of Scope) | Completed | 2026-12-21 | 2026-12-21 | Step 2 stale check clean; freshness exit 1 re-verified (archived source issue). Before file run: 6 passed in 12.65 s; down-service tests 3.05 / 3.07 / 3.11 s. Combined before run recorded in procedure 03's Notes (55.35 s) |
| 2 | Change `LLM_HEALTH_INTERVAL` to `"0"` at `:102` and re-run the file serially, recording the after durations | Completed | 2026-12-21 | 2026-12-21 | One-character edit at `:102`; `deploy/setup_services.sh` untouched. After file run: 6 passed in 6.30 s; the three down-service tests 1.00-1.02 s each (about 2 s of sleep removed per test, as designed). Files: `tests/deploy/test_setup_services_llm_gate.py` |
| 3 | Run the validation sequence: pytest this file, ruff format/check, mypy, `tools/check_test_taxonomy.py` | Completed | 2026-12-21 | 2026-12-21 | After-run pytest 6 passed; ruff format/check clean; mypy clean (3-file run with procedures 02-03); taxonomy no findings |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no documentation change in scope |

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
- **Requirement ID**: REQ-001 (candidate decision), REQ-002 (integer interval shortening), REQ-005 (before/after measurement)
- **Source issue**: `issues/20261220-121041_testwait001_slow-test-real-waits.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-195736_testwait001_slow-test-real-waits.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-100522
- **Related target files**: `tests/deploy/test_setup_services_llm_gate.py`
