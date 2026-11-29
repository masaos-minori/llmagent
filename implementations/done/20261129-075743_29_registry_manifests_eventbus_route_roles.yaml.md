## Goal

Regenerate the committed route-role manifest so the new ADMIN decommission route carries its role
entry (REQ-001; AC-8).

## Scope
**Release unit**: retention-core

- Updates `registry/manifests/eventbus_route_roles.yaml` (Plan row 29, generated content).

## Assumptions

- Document 27 registers the route before this row runs; the generator reads live code, so an
  un-landed route produces no entry.
- `tools/generate_reference_table.py` already enumerates `scripts/eventbus/admin_route.py` in
  `_EVENTBUS_ROUTE_MODULES` (`:501-:509`), so no generator change is required.

## Design decisions

- Regenerate only; never hand-edit a manifest. The generator writes the manifest from the registered
  FastAPI routes and their `require_role` dependencies.
- Restrict the run with `--type eventbus` so no other domain's manifest or guarded block is rewritten
  in this commit (Plan Assumptions: manifest regeneration is re-run after each merged Plan).

## Alternatives considered

- Hand-adding the entry to keep the diff small — rejected: `--check` compares the committed manifest
  against live sources and a hand-written entry is exactly the drift the gate exists to catch.

## Implementation
### Target file
`registry/manifests/eventbus_route_roles.yaml`

### Procedure

- Run `uv run python tools/generate_reference_table.py --manifests --type eventbus` and commit the
  regenerated file.
- Confirm the new entry names `route: /admin/consumers/{consumer_id}/decommission`,
  `method: POST`, and `roles:` containing the Admin role, in the generator's existing
  route-sorted order.

### Method

- Generator output only; no manual edits to the YAML.

### Details

- The file is a fact manifest with no guarded documentation block of its own, so the only expected
  diff is the added entry (and the re-rendered `eventbus_08` block, document 31).

## Compatibility considerations

- Plan adrr007, adrr008, and adrr009 regenerate manifests for their own rows; a regenerated file from
  another merged Plan must be rebased, not overwritten (Plan Assumptions).

## Security considerations

- N/A: generated artifact. Its value is that the role assignment is machine-derived from the code.

## Rollback considerations

- N/A: revert the commit together with documents 27-28.

## Validation plan

- `uv run python tools/generate_reference_table.py --check --type eventbus`
- `uv run pytest tests/eventbus/test_eventbus_route_registry.py -q`

## Completion criteria

- AC-8: the committed manifest names the new route with its Admin role and reports no drift against
  the live route surface.

## Out of Scope

- The route itself (document 27) and the API-symbol manifest (document 30).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest with the eventbus-scoped generator run | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation commands in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Related target files**: `registry/manifests/eventbus_route_roles.yaml`
