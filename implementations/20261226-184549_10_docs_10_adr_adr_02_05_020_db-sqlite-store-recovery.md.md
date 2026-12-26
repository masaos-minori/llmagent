## Goal
- ADR-020 consequence note (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit
- One file plus listed companions.

## Assumptions
- Plan claims verified against current source.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: fixed by the Plan.

## Implementation
### Target file
`docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`
### Procedure
GATED: add the note only after the maintainer's answer.
### Method
Edit in place.
### Details
N/A: stated in Procedure.

## Compatibility considerations
N/A: no public contract change beyond the Plan.

## Security considerations
N/A: covered by the Plan's Design.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- documentation gates (`uv run python tools/run_validation_gates.py`).

## Completion criteria
- The Procedure is applied and the validation passes.

## Out of Scope
- Anything outside the Plan's Scope.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: UNK-02 - ask the maintainer whether the ADR-020 note needs formal approval before editing |
| 2 | Add or update tests per Validation plan | Pending | — | — | Gated: UNK-02 - ask the maintainer whether the ADR-020 note needs formal approval before editing |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: UNK-02 - ask the maintainer whether the ADR-020 note needs formal approval before editing |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Gated: UNK-02 - ask the maintainer whether the ADR-020 note needs formal approval before editing |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261226-152540_sessid001_session-identity-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160542_sessid001_session-identity-reuse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-184549
- **Related target files**: `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`
