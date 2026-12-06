## Goal

Record the dispatch gate and the transport attachment in the routing order the plan changes.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 22): Modify: record that dispatch is gated on a committed intent and that the outcome is attached at the transport boundary.

## Assumptions

- `docs/00_index.md` MCP server implementation task-scope row names this doc.
- Correction (verified 2026-12-06): the doc's dispatch flow diagram is the server-side path and does not name the Agent-side state-row order, so the gate is recorded as a bullet in `Dispatch Gate Behavior` with the row states reached by link to `db_09`, which owns them.
- Correction (verified 2026-12-06): the intent-failure code the implementation emits is `database_unavailable` (`_INTENT_FAILURE_ERROR_CODE` in `scripts/agent/tool_runner.py`), a member of `ERROR_CODES`. The name `audit_intent_persist_failed` in the Plan's Phase 3 wording is not a registry member and is not emitted anywhere in `scripts/`, so the doc records `database_unavailable`; the outcome named with it is `confirmed_not_applied`.
- Correction (verified 2026-12-06): the refused dispatch moves the row to the terminal non-replayable state `failed` (`scripts/agent/workflow/models.py` comment), which is what the recorded decision keeps unchanged. The gate itself does not write `reconciliation_required`; that value is reported as `dedup_state` through the existing refusal, which is row 11's behavior.

## Design decisions

- The dispatch doc owns the routing order; the gate is stated in routing terms, not implementation terms.

## Alternatives considered

N/A: the routing order changes, so the doc cannot keep the ungated order.

## Implementation
### Target file
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

### Procedure
State that dispatch is gated on a committed intent and that the outcome is attached at the transport boundary.

### Method
Describe the order between `pending` and `dispatch_starting` and the boundary attachment.

### Details
Lightweight docs row.



## Compatibility considerations

Other MCP docs point to this section instead of restating it.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc records the gate and the attachment.

## Out of Scope

The implementation detail in `scripts/agent/tool_runner.py`, which is a plan row, not a doc change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-181408 | 20261206-181408 | Documentation-only cycle. Changed file: docs/22_mcp/mcp_03_01_dispatch-and-routing.md. Gate recorded as a bullet in Dispatch Gate Behavior, outcome-based routing as a bullet in Idempotency and retry. |
| 2 | Update the documentation text per Procedure | Completed | 20261206-181408 | 20261206-181408 | Routing order stated in routing terms with the row states reached by link to db_09 and the vocabulary by link to mcp_02_03; the intent-failure code recorded as database_unavailable per current source. |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-181408 | 20261206-181408 | Docs gates pass; tests/docs/test_db_ownership_boundaries.py 6/6 pass. |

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
- **Requirement ID**: REQ-004, REQ-009, REQ-012; AC-1, AC-4
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
