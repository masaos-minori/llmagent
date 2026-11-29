## Goal

Reject replay from a purged sequence position with a machine-readable 410 and advertise the persisted replay floor (REQ-003 floor semantics; AC-3 alongside document 07).

## Scope
**Release unit**: retention-core

- Adds the floor gate and 410 response to `scripts/eventbus/replay_route.py` (Plan row 6).

## Assumptions

- The floor is `retention_state.earliest_available_seq` (document 01/04); the route reads it and never computes eligibility (Plan Design flow). The fallback floor is 0 — with retention disabled the route behaves as it does today (Plan Assumption).
- The replay router is a module-level `APIRouter` (`replay_route.py:19`) included by `app.py:237`;
  the floor is read inside the existing handler, so no router or manifest change is needed for this
  behavior — only for the new ADMIN route (documents 27-31).

## Design decisions

- Reject when the requested `since_seq` is older than the floor; a position at or above the floor behaves exactly as today.
- Floor source is `retention_state` (document 04); the route reads it through an injected callable alongside the existing repository arguments so the tests keep using fakes.
- 410 body JSON: `{"error": "replay_position_expired", "requested_seq": <n>, "earliest_available_seq": <floor>}` — the error string is fixed by Plan AC-3 and mirrored by document 07.

## Alternatives considered

- Silently clamping the cursor up to the floor: rejected — consumers must know replay was truncated (AC-3 requires an explicit 410).
- Recomputing eligibility from delivery state at request time: rejected — AC-2/AC-7 require persisted-state reads on request paths.

## Implementation
### Target file
`scripts/eventbus/replay_route.py`

### Procedure

- In `replay` (`replay_route.py:30-77`): after the audit record (`:39-46`) and before the
  `_fetch_and_count` lock acquisition (`:48-58`), read the floor and return the JSONResponse above
  with status 410 when `since_seq` is below it. No fetch or count runs on the rejected path (Plan
  row 6: "before fetching or counting").

### Method

- Single new dependency-injection point (a floor reader alongside the existing replay repository argument). The existing replay tests (`tests/eventbus/test_eventbus_replay_pagination.py`, `tests/eventbus/test_eventbus_replay_subscribe.py`) drive this route through `TestClient` with a real `tmp_path` database; document 10 seeds `retention_state` directly rather than stubbing repositories.

### Details

- The route's existing error contract (missing token 401, unknown topic 404, malformed cursor) is unchanged; 410 is a new status for this route only (Plan Risk: clients not expecting 410 — mitigated by the documented contract in `docs/24_eventbus/eventbus_11_replay_endpoint.md`, document 13).

## Compatibility considerations

- With retention disabled and `earliest_available_seq = 0` no request can be below the floor, so existing behavior is byte-identical; `tests/eventbus/test_eventbus_replay_pagination.py` and `tests/eventbus/test_eventbus_replay_subscribe.py` stay green.

## Security considerations

- The 410 body exposes only sequence numbers already visible in the stream; no topic content or participant identifiers are disclosed.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_replay_floor.py tests/eventbus/test_eventbus_replay_pagination.py tests/eventbus/test_eventbus_replay_subscribe.py -q` (document 10).
- `uv run pytest tests/eventbus/test_eventbus_route_registry.py -q` (unchanged role map; the role-manifest parity gate is this test — there is no standalone `check_route_authz_roles` tool).

## Completion criteria

- AC-3: `since_seq` below the floor yields the 410 body with `error="replay_position_expired"`, no partial stream, and no `consumer_offsets` write.

## Out of Scope

- The subscribe variant of the contract (document 07) and the floor write path (document 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-003` (state-aware replay semantics)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/replay_route.py`
