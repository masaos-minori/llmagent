## Goal

Add the 410 outcome to the `/replay` and `/subscribe` endpoint-group rows and register the new ADMIN decommission route in the API reference index (REQ-003, REQ-001; AC-3, AC-1).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_02_api-reference-index.md` (Plan row 14).

## Assumptions

- The Endpoint Groups table (`:22-28`) is a document-index table (one row per endpoint document), and the role table (`:40-46`) names the ADMIN role's example endpoint as `POST /admin/topics/authorization` (`:46`).
- Documents 06-07 (410 behavior) and 27 (ADMIN route) land first.

## Design decisions

- Extend the two existing Endpoint Groups description cells with the 410 outcome rather than adding new rows: the index points at documents, not status codes, and the replay and subscribe endpoints already have rows (`:25-26`).
- Extend the ADMIN row's example enumeration in place (`:46`) with `POST /admin/consumers/{consumer_id}/decommission`, keeping the row's required-body caveat intact.

## Alternatives considered

- A dedicated status-code table in the index: rejected — status codes are owned by the per-endpoint documents (`eventbus_11_replay_endpoint.md`, `eventbus_03_dlq_operations.md`).

## Implementation
### Target file
`docs/24_eventbus/eventbus_02_api-reference-index.md`

### Procedure

- Row 25 (`GET /replay`): append "HTTP 410 on expired replay positions" to the description cell.
- Row 26 (`GET /subscribe`): append the same clause to the publish/subscribe description cell.
- Row 46 (ADMIN access cell): add the decommission route to the enumerated examples.

### Method

- Cell-level edits only; table structure and Keywords section unchanged.

### Details

- Wording must match document 13's contract sentence so the docs consistency checker sees one contract.

## Compatibility considerations

- This file is regenerated-adjacent but not generated content; `tools/generate_reference_table.py --check` covers `eventbus_08_reference_api.md` (document 31), not this index.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain eventbus`, and `uv run pytest tests/eventbus/test_eventbus_route_registry.py -q` once documents 28-29 land the pins and regenerate the manifest (the role-manifest parity gate is this test — there is no standalone `check_route_authz_roles` tool).

## Completion criteria

- AC-3 and AC-1: the index reflects both the 410 outcome and the new ADMIN route.

## Out of Scope

- The endpoint-level contracts (documents 13, 23) and the manifest regeneration (document 29).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-110856 | 20261129-110856 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |
| 2 | Run the validation sequence (`rules/tool-gates.md` docs checks) | Completed | 20261129-110856 | 20261129-110856 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_02_api-reference-index.md`
