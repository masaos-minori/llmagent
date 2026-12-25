## Goal
- Slim `_cmd_session` to parsing and dispatch.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the source Plan.

## Design decisions
- Behavior-preserving change; see the source Plan.

## Alternatives considered
N/A: small row

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure
Delete `_rag_rebuild_fts`, `_rag_prune_vec`, `_rag_recover`. Add `_maintenance_routes(rest)` before `_cmd_session` and move the `routes` literal into it.

### Method
The three RAG routes are lambdas taking `stop` and calling `RagMaintenanceService(self._ctx.cfg.db).<op>(stop=stop)`.

### Details
Keep one copy of the per-call comment and the stop-ingestion note on `rag-recover`. Drop the three result-model imports that become unused.

## Compatibility considerations
N/A: no external interface change

## Security considerations
N/A: no security control is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands` passes.

## Completion criteria
- The change above is applied and validation passes.

## Out of Scope
- Anything outside the named code location.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-180530 | 20261225-180530 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-180530 | 20261225-180530 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-180530 | 20261225-180530 |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-164714_cmdsess001_move-the-maintenance-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-175717_cmdsess001_move-the-maintenance-route.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-175918
- **Related target files**: `scripts/agent/commands/cmd_session.py`
