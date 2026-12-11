## Goal
Extend the health tier coverage with the approved-contract assertions (`REQ-003`): `GET /health` after a failed authorization sweep cycle reports `authz_sweep_failing` with `liveness` true and `readiness` true, and the health body carries no token material.

## Scope
**Release unit**: N/A: not part of a release unit

Test-only extension (Plan Phase 4). It lands after `implementations/20261211-091833_01_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md` so the new assertions cite the approved Decision Detail 19.

## Assumptions
- The test to extend is `test_health_503_when_sweep_cycle_failed` at `tests/eventbus/test_eventbus_health.py:886-903` (uses the `sweep_stub_client` fixture defined at `:77-110`, which stubs `eventbus.authz_ttl.sweep_expired_authorizations` to raise and builds the app with `auth_token="test-token"`); it already asserts HTTP 503, the reason, and `liveness` true, but not `readiness` — the gap the Plan row cites (`:887-903`), verified at the Plan's `Evidence revision` and unchanged since.
- `readiness` stays true under `authz_sweep_failing` because the tier computation flips `readiness` only for db/capacity/retention criticals (`scripts/eventbus/health_route.py:63-70`, `:322`, read-only reference); the assertion pins the approved rule, not a redesign.

## Design decisions
- Extend the existing failure-tier test with the missing assertions instead of adding a parallel test: one test per tier scenario keeps the tier table in the file a complete map of the health contract.
- Docstrings of the extended assertions cite ADR-013 Decision Detail 19 (Plan Design "test-first contracts"), matching the seq 03 document's convention.

## Alternatives considered
- New standalone readiness-tier test: rejected — the scenario's client, stub, and wait helper (`_wait_for`) already exist in the same class; a parallel test duplicates fixture setup without adding a scenario.

## Implementation
### Target file
`tests/eventbus/test_eventbus_health.py`

### Procedure
1. In `test_health_503_when_sweep_cycle_failed` (`tests/eventbus/test_eventbus_health.py:886-903`), add `assert body["readiness"] is True` next to the existing `liveness` assertion, and assert the response body carries no token material: `assert "test-token" not in resp.text` (the stub config's `auth_token` value at `:104`).
2. Keep every existing assertion and both sweep-tier tests (`test_health_503_when_sweep_task_stopped` at `:873-884`, unchanged) intact; update the test docstring to name the approved rule (Decision Detail 19: failing cycle degrades without changing `liveness` or `readiness`).

### Method
Assertion-level additions inside the existing test body; no fixture or helper changes.

### Details
- The stopped-task tier (`:873-884`) already fails `liveness`; do not add `readiness` assertions there — the Plan row scopes only the `authz_sweep_failing` tier.
- Deterministic: reuses `_wait_for` on `last_authz_sweep_result`; no sleeps.

## Compatibility considerations
- Pairs with the seq 02 page wording (`docs/24_eventbus/eventbus_10_health_endpoint.md`): the page's gate table rows (`:72-81`) stay unchanged and this test is their pinned behavior.
- Test-only change: no exported symbols; generated reference and manifests unaffected.

## Security considerations
- Pins the visibility half of the approved rule: 503 with the reason every failed cycle (operator-actionable sustained failure) and no bearer token in health bodies (INV-05).

## Rollback considerations
- Revert the commit restores the prior assertion set; the tier semantics of `scripts/eventbus/health_route.py` never changed, so no coupling beyond the docstring citation.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_health.py -q` | `authz_sweep_failing` with `liveness` true and `readiness` true; body carries no token |
| `uv run pytest tests/eventbus -q` | Green; existing tier tests pass unchanged |
| `uv run ruff format --check tests/eventbus/test_eventbus_health.py` and `uv run ruff check` (same file) | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-3`: health after a failed cycle reports `authz_sweep_failing` with `liveness` true and `readiness` true, and the health body contains no token material; the docstring cites Decision Detail 19.

## Out of Scope
- The TTL grant-usage/recovery tests (seq 03 document) and the documentation wording (seq 01, seq 02 documents).
- Any change to `scripts/eventbus/health_route.py` (read-only, REQ-004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend `test_health_503_when_sweep_cycle_failed` per Procedure 1-2 | Completed | 20261211-110416 | 20261211-110416 | readiness+token assertions added to test_health_503_when_sweep_cycle_failed; docstring cites Decision Detail 19 |
| 2 | Run the Validation plan batteries | Completed | 20261211-110416 | 20261211-110436 | health tests 45 passed; ruff+mypy clean; gates Pass; full suite at plan-batch end |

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
- **Requirement ID**: `REQ-003` (health tier assertions under `authz_sweep_failing`)
- **Source issue**: `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080147_evbc002_authz-ttl-readiness-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091833
- **Related target files**: `tests/eventbus/test_eventbus_health.py`
