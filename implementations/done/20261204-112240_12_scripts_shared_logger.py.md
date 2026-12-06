## Goal

Remove the audit-log file path from the structured-log example.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 12): Modify: the structured-log example no longer names an audit log file as an audit sink.

## Assumptions

- Audit records move to the store; the example is the path the issue names.

## Design decisions

- The example is documentation inside a module docstring; the structured-log path every server uses stays unchanged.

## Alternatives considered

N/A: the example names a retired sink, so it cannot stay.

## Implementation
### Target file
`scripts/shared/logger.py`

### Procedure
Replace the `/opt/llm/logs/audit.log` example path (line 13) with a non-audit sink example.

### Method
Edit only the example line; no behavior change.

### Details
Lightweight row: one docstring line, no public-contract, persistence, or security impact.



## Compatibility considerations

N/A: docstring example only.

## Security considerations

N/A: no behavior change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/shared/test_logger.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/shared/test_logger.py` — No assertion change is required; confirm the module tests still pass. Run `uv run pytest tests/shared/test_logger.py -q`.

## Completion criteria

No audit log file path remains in the module's example.

## Out of Scope

The reading procedure documentation (`docs/22_mcp/mcp_06_05_reading-audit-logs.md`, Plan row 58).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/shared/logger.py |
| 2 | Confirm the module test stays green per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/shared/test_logger.py: 31 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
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
- **Requirement ID**: REQ-013 (audit-log file paths and readers migrated or retired)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/shared/logger.py`
