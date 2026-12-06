## Goal

Replace the dedicated audit-file writer with a client append while retaining the outcome.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 31): Modify: the dedicated JSON-Lines writer is replaced by a client append; `outcome_unknown` retained.

## Assumptions

- A dedicated file is audit evidence, not non-evidence observability; no second destination exists (ADR-018 INV-06, Fallback Policy).

## Design decisions

- One entry point per process; the writer must not choose its own failure policy.

## Alternatives considered

N/A: keeping the dedicated file keeps a second destination, which the Fallback Policy forbids.

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_security.py`

### Procedure
Replace `_write_github_audit_log()` (line 218) with a client append; keep `outcome_unknown` behavior.

### Method
Append through the client; keep `GitHubAuditError` as the consumer-visible error that carries the failure state.

### Details
8220 B headroom under the 32768 B gate (re-measured 2026-12-04).



## Compatibility considerations

The dedicated file path is retired; the reading documentation changes in Plan row 58.

## Security considerations

Fail-closed: a failed append is refused, never reported as success.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/github/test_github_write_outcomes.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/github/test_github_write_outcomes.py` — Assert the store record instead of the dedicated audit file, and the retained outcome. Run `uv run pytest tests/mcp_servers/github/test_github_write_outcomes.py -q`.

## Completion criteria

No dedicated audit file is written by this module.

## Out of Scope

The reading procedure documentation (Plan row 58).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/github/github_service_security.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/github/test_github_write_outcomes.py: 32 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the module-size gate | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-003 (retention of `outcome_unknown`), REQ-013 (audit-log file paths retired)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`
