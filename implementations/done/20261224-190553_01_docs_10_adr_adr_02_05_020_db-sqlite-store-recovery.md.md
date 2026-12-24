## Goal
Apply the ADR split (`REQ-001`, `REQ-002`) to `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`.

## Scope
**Release unit**: adr-split

## Assumptions
- The owner approved the split on 2026-12-24.

## Design decisions
- Meaning is unchanged; only ownership, identifiers, and references move.

## Alternatives considered
N/A: the Plan fixes the split boundary and identifier map.

## Implementation
### Target file
`docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` (new)
### Procedure
1. Create the file with every required ADR heading.
2. Copy the recovery text verbatim from ADR-008 and renumber DD-14..DD-22 to DD-01..DD-09 and INV-13..INV-18 to INV-01..INV-06.
### Method
Exact text replacement; each old text must occur the stated number of times.
### Details
See the Plan's Design section for the identifier map.

## Compatibility considerations
N/A: no code behavior or interface changes.

## Security considerations
N/A: no security decision changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py && uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The replacements are applied and the validation command passes.

## Out of Scope
- Any change to a decision or to code behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in Implementation > Procedure | Completed | 20261224-192537 | 20261224-192537 | Applied and verified: ADR checkers and full pytest pass. |
| 2 | Run the validation command | Completed | 20261224-192537 | 20261224-192537 | Applied and verified: ADR checkers and full pytest pass. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-184931_adrsplit001_split-recovery-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-185705_adrsplit001_split-recovery-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-190553
- **Related target files**: `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`
