## Goal
Delete the unused `COMPLETION_OUTCOMES` and identity `EXTENSIONS`.

## Scope
**Release unit**: N/A: not part of a release unit
- Delete `EXTENSIONS`; use `fmt` as the suffix.

## Assumptions
N/A: none

## Design decisions
- `fmt` is rejected unless in `EXPORT_FORMATS`, so the suffix is identical.

## Alternatives considered
N/A: single function-level refactor without contract impact.

## Implementation
### Target file
`scripts/audit_store/maintenance_export.py`
### Procedure
Delete `EXTENSIONS`; use `fmt` as the suffix.
### Method
Edit in place; no behavior change.
### Details
`fmt` is rejected unless in `EXPORT_FORMATS`, so the suffix is identical.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
The `fmt not in EXPORT_FORMATS` guard precedes the name and stays.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/audit_store/ -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -nw 'COMPLETION_OUTCOMES|EXTENSIONS' scripts/audit_store` returns nothing. `tests/audit_store` passes unmodified.

## Out of Scope
Members pinned by tests (`REQUEST_KINDS`, `FINDING_REASONS`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | |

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
- **Source issue**: issues/20261225-165433_auditdead001_remove-the-unused-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-185443_auditdead001_remove-the-unused-completion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-185556
- **Related target files**: `scripts/audit_store/maintenance_export.py`
