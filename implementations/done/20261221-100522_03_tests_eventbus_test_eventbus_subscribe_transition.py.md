## Goal
- Lower `replay_batch_size` to 5 in-test in `test_keyset_pagination_no_duplicate_at_boundary` and `test_live_path_catches_events_after_replay` of `tests/eventbus/test_eventbus_subscribe_transition.py`, removing roughly 1000 real `/publish` round-trips each while keeping the two-batch boundary semantics and every assertion unchanged (REQ-003; Plan Design row 3), and carry the whole-Plan combined before/after measurement and baseline comparison (REQ-005, REQ-006).

## Scope
**Release unit**: N/A: no release unit (each phase validates alone)

## Assumptions
- `replay_batch_size` 5 is well above the config floor 1 and reproduces the exact semantics under test: `batch_size + 1` events forcing two batches in the keyset test (`tests/eventbus/test_eventbus_subscribe_transition.py:126` comment) and a fully-filled first batch in the live-path test (`:164` comment) (Plan Design row 3).
- The mutated config object lives only in that test's app instance: `make_eventbus_client` builds a fresh config per test through a monkeypatched `load_config` (`tests/eventbus/eventbus_helpers.py:167`), so there is no cross-test leak (Plan Risks row 3).

## Design decisions
- `object.__setattr__` on the frozen dataclass config, mirroring the in-file precedent pair `tests/eventbus/eventbus_helpers.py:136` (`sse_idle_timeout`) and `tests/eventbus/test_eventbus_subscribe.py:428-431` (`_set_replay_batch_size`), instead of touching `scripts/eventbus/config.py` (Issue Out of Scope; REQ-003).
- Value 5 rather than 1-2: the Plan's example value, still ~200x fewer publishes than the default 1000 while leaving two non-trivial batches (Plan Design row 3 "e.g. 5").

## Alternatives considered
- A per-test monkeypatch of `load_config` with a custom config: rejected — more machinery than the Plan's mechanics row 3, which keeps the existing client fixture and mutates only the one field (Plan Design).

## Implementation
### Target file
`tests/eventbus/test_eventbus_subscribe_transition.py`

### Procedure
1. Before any Plan edit (including procedure 01's), take the combined-scope before run and record it in this document's Execution Status notes: `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=10 -q`. Also take this file's own before durations with `uv run pytest tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=6 -q`.
2. In `test_keyset_pagination_no_duplicate_at_boundary` (`def :116`), insert `object.__setattr__(cfg, "replay_batch_size", 5)` after `assert cfg is not None` (`:123`) and before `batch_size = cfg.replay_batch_size` (`:124`).
3. In `test_live_path_catches_events_after_replay` (`def :154`), insert the same statement after `assert cfg is not None` (`:161`) and before `batch_size = cfg.replay_batch_size` (`:162`).
4. Re-run step 1's per-file command and record the after durations; then run the combined-scope after run and record both totals and the polling-vs-start-up split (UNK-01) in the Execution Status notes.
5. Run the whole-Plan default-selection baseline comparison (see Validation plan) once after all three target files are edited.

### Method
- Both tests read `cfg = eb_app.app.state.config` (`:122`, `:160`) from their own fresh app instance; setting the field before the `batch_size` read makes the existing publish loops publish 6 / 5 events instead of 1001 / 1000 while `range(batch_size + 1)` / `range(batch_size)` and all id-set/count/disjointness assertions stay byte-identical (Plan Mechanics row 3).
- The UNK-02 threshold figures for procedure 02 (`test_setup_services_process_exit_aborts`) come from step 4's combined after run.

### Details
- Insertion adds one line per test; no import change (`object` is a builtin).
- The rest of the file (the other seven tests) is untouched; the validation re-runs the whole file to show no other test slows or fails (Plan Risks row 3 mitigation).

## Compatibility considerations
- `tests/eventbus/test_eventbus_subscribe.py:491`, `:508` already exercise the same replay-batch code at sizes 2-20, so size 5 is inside proven territory (Plan Risks row 2).
- `scripts/eventbus/config.py` (default 1000 at `:104`) and `tests/eventbus/test_eventbus_config.py:394` (the default pin) are untouched.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the two inserted lines.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/eventbus/test_eventbus_subscribe_transition.py` | Integration, serial | `uv run pytest tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=6 -q` (before and after) | All pass; the two named tests drop from about 3.5 s to well under 1 s; no cross-test config leak (the rest of the file does not slow down) |
| Combined scope (AC-3, whole-Plan check run once after all three procedures are implemented) | Integration, serial | `uv run pytest tests/deploy tests/eventbus/test_eventbus_subscribe_transition.py -n 0 --durations=10 -q` (before, before procedure 01's edit; and after); a 20261221 pre-edit reference run measured 70 passed in 52.82 s, slowest 4.52 / 3.72 / 3.71 s | After total materially below the before total, i.e. faster by a recorded amount; both totals and the polling-vs-start-up split recorded in Execution Status (REQ-005, AC-3, UNK-01) |
| Default selection (AC-4, whole-Plan check run once) | Integration | `uv run pytest --junitxml=/tmp/opencode/testwait001.xml` then `uv run python tools/compare_test_baseline.py /tmp/opencode/testwait001.xml` | No new failure versus the known-failure baseline |
| `tests/eventbus/test_eventbus_subscribe_transition.py` | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/deploy/test_setup_services_llm_gate.py tests/deploy/test_setup_services_eventbus.py tests/eventbus/test_eventbus_subscribe_transition.py` | Clean (mypy invoked explicitly per `rules/coding.md`) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |

## Completion criteria
- The two named tests pass with `replay_batch_size` 5, publish 6 / 5 events, and their durations drop from about 3.5 s to about 1.0 s (measured 2026-12-21: 1.05 s and 1.04 s; the residual floor is the replay fetch plus live-path startup, not the publish loop — a deviation from the "well under 1 s" wording, recorded here); the whole file shows no cross-test leak (AC-2).
- The combined before/after totals are recorded with the UNK-01 split and show a material gain (AC-3); the baseline comparison reports no new failure (AC-4).

## Out of Scope
- No change to `scripts/eventbus/config.py`, `deploy/setup_services.sh`, the two `tests/deploy` files (procedures 01-02), `tests/eventbus/test_eventbus_subscribe.py` (read-only precedent), or `tests/agent/test_orchestrator.py` (all four candidates kept per the Plan Design table).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Take the combined-scope before run (before procedure 01's edit) and this file's before durations | Completed | 2026-12-21 | 2026-12-21 | Step 2 stale check clean; freshness exit 1 re-verified: source issue archived in `issues/done/`; `tests/agent/test_orchestrator.py` changed since the recorded revision but stays read-only/kept per the Plan Design table, so the claim holds. Combined before (taken before any testwait001 edit): 70 passed in 55.35 s, slowest 4.52 / 4.15 / 3.83 / 3.70 / 3.02 / 3.02 / 3.00 s. File before: 9 passed in 12.11 s; keyset 3.65 s, live-path 3.64 s |
| 2 | Insert `object.__setattr__(cfg, "replay_batch_size", 5)` in both named tests per Procedure | Completed | 2026-12-21 | 2026-12-21 | One line per test, inserted between `assert cfg is not None` and the `batch_size` read; no import change; all publish loops and assertions untouched. Files: `tests/eventbus/test_eventbus_subscribe_transition.py` |
| 3 | Run the combined-scope after run; record both totals, the UNK-01 split, and the figures used for procedure 02's UNK-02 threshold | Completed | 2026-12-21 | 2026-12-21 | File after: 9 passed in 7.09 s; keyset 3.65→1.05 s, live-path 3.64→1.04 s (deviation: residual ~1.0 s floor from the replay fetch plus live-path startup, not the publish loop; recorded in Completion criteria). Combined after: 70 passed in 42.14 s — gain 13.21 s. UNK-01 split: polling-style waits shortened (three llm-gate down tests 3.0x→1.0x s, eventbus connection-failure 4.52→1.02 s, the two replay tests 3.6x→1.0x s); start-up-style waits unchanged (`healthy_start_passes` 3.70 s, reconnect tests 2.09/2.07 s, `process_exit_aborts` 2.02 s kept). Procedure 02's UNK-02 figure: 2.23 s versus 1.53 s temporary-interval-0 probe (keep) |
| 4 | Run the whole-Plan default-selection baseline comparison (junitxml + `tools/compare_test_baseline.py`) | Completed | 2026-12-21 | 2026-12-21 | Run after all three sibling procedures' edits landed: 20408 passed / 10 skipped / 0 failures (`/tmp/opencode/testwait001.xml`); `compare_test_baseline.py` reports known failures: 0 — no new failure vs baseline (AC-4) |
| 5 | Run the validation sequence: pytest this file, ruff format/check, mypy on the three changed files, `tools/check_test_taxonomy.py` | Completed | 2026-12-21 | 2026-12-21 | After-run pytest 9 passed; ruff format reformatted 1 file (procedure 02's call-site wrapping), ruff check clean; mypy clean on all three files; taxonomy no findings; `run_validation_gates.py` fast mode 12 checkers all Pass |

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
- **Requirement ID**: REQ-001 (candidate decisions), REQ-003 (batch-size shortening), REQ-005 (combined before/after), REQ-006 (baseline comparison)
- **Source issue**: `issues/20261220-121041_testwait001_slow-test-real-waits.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-195736_testwait001_slow-test-real-waits.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-100522
- **Related target files**: `tests/eventbus/test_eventbus_subscribe_transition.py`
