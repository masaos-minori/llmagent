## Goal

Amend ADR-018 with the audit-required definition and the recorded approval.

## Scope
**Release unit**: F documentation

Phase 8 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 60): Modify: add the definition that an audit-required operation is a side-effecting operation, so READ tools are not audit-required; recorded as an amendment with the owner approval of 2026-12-04 (option C) in the Approval Record.

## Assumptions

- Owner approval of 2026-12-04 (option C) is the decision source: READ tools are not audit-required, run without a committed audit event, health is `degraded`, side-effecting capabilities are `unavailable`, the READ `tool_exec` failure is counted and reported, and only READ `tool_exec` events are an approved silent-skip exception.

## Design decisions

- Decision 7, INV-04, and the Failure Policy use the term without defining it; the rationale of Decision 4 (lines 150-154, re-measured 2026-12-04) derives the rule from the existing side-effecting denial.

## Alternatives considered

N/A: the alternative reading would make READ tools audit-required, which the recorded decision rejects.

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Procedure
Add the definition to Decision 7 and record the approval in the Approval Record.

### Method
State the definition in one clause tied to the `classify_operation_type` side-effecting classification; cite the owner approval of 2026-12-04.

### Details
Lightweight docs row on an `Accepted` ADR; the ADR index check reads the amendment.



## Compatibility considerations

The ADR is `Accepted`; an amendment needs the recorded approval and is read by the ADR index check.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.

## Completion criteria

ADR-018 defines audit-required operations as side-effecting operations with the approval recorded.

## Out of Scope

The health wording, which Plan row 61 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md; the read-only start when the Writer is unavailable was recorded as the ADR decision; the cited node now names `scripts/audit_store/events.py::AuditEvent` |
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
- **Requirement ID**: REQ-016 (ADR-018 defines an audit-required operation as a side-effecting operation)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
