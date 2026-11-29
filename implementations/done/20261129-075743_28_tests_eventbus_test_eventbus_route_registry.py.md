## Goal

Extend the registered-surface pins so the new ADMIN decommission route is covered by the route
parity assertions (REQ-001; AC-8).

## Scope
**Release unit**: retention-core

- Updates `tests/eventbus/test_eventbus_route_registry.py` (Plan row 28).

## Assumptions

- Document 27 adds the route before this row runs; the pins are data, so the test fails loudly
  until both land.
- The parity assertions compare three sources: the registered FastAPI routes, the committed
  `registry/manifests/eventbus_route_roles.yaml`, and these pins, so this row and documents 29-30
  must land together.

## Design decisions

- Add data only: the assertions themselves (`:73`, `:137-:161`) already enumerate routes, roles, and
  manifest entries, so no new test logic is needed.
- Keep the pin ordering convention of the existing entries so the diff stays a one-line-per-entry change.

## Alternatives considered

- Deriving the pins from the registered routes at test time — rejected: the pin list is the assertion
  that the surface did not change silently.

## Implementation
### Target file
`tests/eventbus/test_eventbus_route_registry.py`

### Procedure

- `EXPECTED_ROUTES` (`:29-:41`): add `("POST", "/admin/consumers/{consumer_id}/decommission")`.
- `EXPECTED_ROUTE_ROLES` (`:42-:56`): add the same `(method, path)` key with the Admin role value,
  using the same value form the existing Admin entry for `POST /admin/topics/authorization` uses.

### Method

- Two entry additions; no assertion or fixture changes.

### Details

- The manifest-parity tests read the committed manifest at `:58` and assert
  `registered == manifest_pairs == EXPECTED_ROUTES` (`:145-:148`), so a stale manifest fails here
  until documents 29-30 are regenerated.
- The role-equality test (`:154-:161`) compares the manifest role with the role the route function
  requires, so the Admin dependency added by document 27 is verified through this row.

## Compatibility considerations

- No behavior change in `scripts/`; this row only keeps the existing contract tests truthful about
  the new route.

## Security considerations

- N/A: test data. The row is what makes an ungated new route fail CI instead of pass silently.

## Rollback considerations

- N/A: revert the commit together with document 27.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_route_registry.py -q`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria

- AC-8: the registered surface, the committed manifest, and the pins all name the new route with the
  Admin role, and the role-equality assertion passes against the route's own dependency.

## Out of Scope

- The route implementation (document 27) and manifest regeneration (documents 29-31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new route and role entries to the pins | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation commands in Validation plan (`rules/toolchain.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-001` (approved registry and its decommission route)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `tests/eventbus/test_eventbus_route_registry.py`
