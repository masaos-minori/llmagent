# Implementation Procedure: tests/eventbus/test_eventbus_retention.py

## Goal
- Add the bounds tests for `get_latest_available_seq` (new) and the tests that a subscriber
  disconnect and a service restart leave `retention_participants` unchanged (REQ-003, REQ-004;
  AC-003, AC-004). Test-only change.

## Scope
**Release unit**: N/A: not part of a release unit (Plan Phase 2; the declared unit covers Phases 1 and 3)

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`;
  `check_evidence_freshness.py` reports this file unchanged since that revision.
- `TestParticipantRegistry` (line 447) asserts registration at first ACK and the decommission update
  only; no test in the file asserts that a connection, token, or lifecycle event leaves the registry
  unchanged (re-confirmed in Step 3), so the stability tests are new evidence.
- The module is 28463 B. `tests/` is not covered by the module-size gate (`rules/tool-gates.md` row 21
  covers `scripts/`, row 22 covers `tools/`), so its size is not a gate finding.
- The module keeps its existing test-taxonomy classification, so no entry in
  `tools/test_taxonomy_baseline.txt` is needed (`rules/tool-gates.md` row 67).
- This row is a test row; `tools/check_plan_target_rows.py` reports the Plan's companion counts, and
  row 3 is not a companion because it names itself in `Related Tests`, so it keeps its own document.
- The new node ids are written into the `ADR-006 INV-19` matrix row by procedure 11, and the manifest is
  regenerated from that row by procedure 10; this document does not edit the manifest or the index.
  The entry the bounds evidence extends is recorded as Plan Unknown UNK-07.

## Design decisions
- Assert the registry rows directly with a `SELECT` on `retention_participants`, as
  `TestParticipantRegistry` already does, because the claim is about persisted participant state and no
  endpoint reports it.
- Bounds tests run against the same fixture (`db`, line 47, a fresh DB built from
  `scripts/eventbus/schema.sql`) and the existing seeding helper `_insert_event` (line 59); no stubbing.
- The lifecycle tests drive the real paths, not flags: a disconnect through the client context manager's
  exit, and a restart by closing and reopening the DB through the app lifespan, as the existing restart
  tests in `tests/eventbus/test_authz_generation_ttl.py` do.

## Alternatives considered
- Asserting the bounds through the HTTP 410 body: rejected, that body reports only the floor and is
  pinned as exactly three keys (Plan row 7, UNK-04).

## Implementation
### Target file
`tests/eventbus/test_eventbus_retention.py`

### Procedure
- Add `TestRetainedHistoryBounds` (new) with three cases: a populated store, an empty store, and a store
  where the highest retained Event is removed by a purge.
- Add `TestParticipantStabilityAcrossLifecycleEvents` (new) with two cases: a subscriber disconnect and a
  service restart, each asserting the seeded participant row is unchanged.

### Method
- Bounds: read through `retention.get_latest_available_seq` and compare with the highest `seq` present in
  `events`; assert the empty store reports `0`, and assert the value moves only after the purge removes the
  highest retained Event, not after an ordinary ack.
- Stability: capture `status`, `registered_at`, `updated_at` before the lifecycle event and compare after it;
  assert no row is removed and no transition to `decommissioned` occurs.
- Keep the deterministic style already used in this module: no wall-clock sleep, no monkeypatched clock
  unless the purge window must be crossed.

### Details
- English docstrings and assertion messages; line length at most 88 characters (`rules/coding.md`).
- Do not write to the production `eventbus.sqlite`; every test uses the `tmp_path` fixture.
- The new class names are the node ids procedure 11 cites, so they must be defined at module level in this
  file for `tools/check_adr_invariant_matrix.py` to resolve them.

## Compatibility considerations
- `tests/eventbus/test_eventbus_replay_floor.py` seeds `retention_state` directly and asserts the floor only,
  so it is unaffected.
- `tools/check_adr_invariant_matrix.py` resolves the cited node ids, so the class names used here must match
  the citation written by procedure 11.

## Security considerations
N/A: test-only change; `uv run bandit -c pyproject.toml` scans `scripts/`, not `tests/`.

## Rollback considerations
N/A: revert the commit. A test file cannot change production behavior.

## Validation plan
- `uv run pytest tests/eventbus/test_eventbus_retention.py -q` — the new classes pass (AC-003, AC-004).
- `uv run python tools/check_test_taxonomy.py` — classification unchanged.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — no suppression.
- Diff-scoped coverage with `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` on
  `scripts/eventbus/retention.py`, which requires these tests to execute the new getter (AC-003).

## Completion criteria
- The bounds tests show the value equals the highest `seq` still in `events`, the empty store reports the
  documented no-purge state, and the value moves only when a purge removes the highest retained Event
  (AC-001, AC-003).
- A disconnect and a restart leave `retention_participants` unchanged in an automated test (AC-004).

## Out of Scope
- The TTL expiry case, which the Plan assigns to `tests/eventbus/test_authz_generation_ttl.py` (procedure 05).
- The `/health` snapshot assertion, which the Plan assigns to `tests/eventbus/test_eventbus_health.py`
  (procedure 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestRetainedHistoryBounds` (new) | Completed | 20261203-002300 | 20261203-003100 | Plan Phase 2; REQ-003; runs after procedure 01; Files: tests/eventbus/test_eventbus_retention.py; TestRetainedHistoryBounds (3 tests) plus the _registry_row helper |
| 2 | Add `TestParticipantStabilityAcrossLifecycleEvents` (new) | Completed | 20261203-002300 | 20261203-003100 | Plan Phase 2; REQ-004; Files: tests/eventbus/test_eventbus_retention.py; TestParticipantStabilityAcrossLifecycleEvents (2 tests): disconnect by closing the streamed response with sse_idle_timeout=1.0, restart by re-entering the TestClient lifespan on the same DB |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-002300 | 20261203-003755 | includes the test-taxonomy gate and the 90% diff-cover gate; end-of-batch run: full suite 2383 passed, diff-cover 100%; test-taxonomy gate reports no findings; 5 new tests pass in 2 s |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | test-only row; the citation edit is procedure 11's target |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. No blocking Unknown in the Plan | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (bounds tests), `REQ-004` (participant-stability evidence)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `tests/eventbus/test_eventbus_retention.py`
