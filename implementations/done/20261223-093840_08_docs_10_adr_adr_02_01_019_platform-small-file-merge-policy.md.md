## Goal
- ADR-019 records that the dead-code flag of the deleted module was resolved by deletion, without changing the decision (REQ-004 ADR-019 records the resolution without changing the decision).

## Scope
**Release unit**: removal
- In-Scope: one dated re-verification note appended after the Dead-code flags table section.
- Out-of-Scope: the table row itself, the inventory tables, and decision item 3.

## Assumptions
- The Plan's owner decision (append a dated note; leave the table and decision text unchanged) was adopted under the standing owner instruction; it is not an individually given approval (Plan Design).
- The ADR already records later re-verifications this way (the existing `Re-verified 2026-12-22 at HEAD 9cb1e124f` paragraph after the same table).

## Design decisions
- Append a new dated note instead of editing the table or decision item 3: editing them would rewrite a dated scan record (Plan Design, rejected options).

## Alternatives considered
- Recorded in the Plan: leaving the ADR unchanged (rejected: an open review case for a deleted file); editing the table in place (rejected: rewrites a dated record).

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure
1. After documents 01, 06, and 07 land, append a new paragraph after the existing `Re-verified 2026-12-22 at HEAD 9cb1e124f` paragraph: `Re-verified <implementation date> at HEAD <commit>: agent/error_injection_service.py has no remaining reference in the repository; the module and its unit test were deleted, resolving its Dead-code flags row by deletion. The recorded table and decision item 3 are unchanged.` Use the actual date and HEAD commit at implementation time.

### Method
- Paragraph append in English; no line of the existing tables or decision items is touched.

### Details
- The Dead-code flags table row stays as the historical scan record; the new note is what tells a reader the flag is closed (Plan row evidence: the inventory would otherwise present a deleted file as an open review case).
- Land with the deletion documents in the same release unit.

## Compatibility considerations
- N/A: documentation text; the documentation gates check structure.

## Security considerations
- N/A: documentation text.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The note states the deletion by module path, the table and decision text are unchanged, and the documentation gates pass (Plan AC-4).

## Out of Scope
- Other Dead-code flags rows (`agent/tool_models.py`, `agent/workflow/validate.py`); every other ADR section.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the dated re-verification note | Completed | 20261223-121321 | 20261223-121322 | Note appended per the quoted wording; HEAD at implementation was 6b4b5bff9. The cited Re-verified 2026-12-22 paragraph exists at line 334. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-002437_replref003_dead-error-injection-service.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015524_replref003_dead-error-injection-service.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093840
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
