## Goal

Record the migrated emission model in the Agent operations doc.

## Scope
**Release unit**: F documentation

Phase 8 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 56): Modify: record the single entry point, the unavailable state, and the retired file-based Agent sink.

## Assumptions

- The doc states that no event is issued when no audit logger is configured and names the silent return as current behavior (lines 54 and 62; line 46 names `agent/tool_audit.py` as the audit writer); those statements become stale as Phase 5 lands.

## Design decisions

- The Agent spec row of `docs/00_index.md` maps this doc, so the change is in task scope.

## Alternatives considered

N/A: leaving the stale statement would document removed behavior.

## Implementation
### Target file
`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`

### Procedure
State the single entry point, the caller-visible unavailable state, and the retired file-based Agent sink.

### Method
Replace the silent-return description with the failure-state description; keep the OpenTelemetry wording unchanged.

### Details
Lightweight docs row.



## Compatibility considerations

Other Agent docs point to this section instead of restating it.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs: pass, no stale claim, no unregistered NC marker.

## Completion criteria

The doc describes the migrated model with no stale claim about the silent return.

## Out of Scope

OpenTelemetry and application-log behavior, unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md |
| 2 | Update the documentation text per Procedure | Completed | 20261206-090121 | 20261206-090121 |  |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |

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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-015 (documentation records the migrated emission model)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`
