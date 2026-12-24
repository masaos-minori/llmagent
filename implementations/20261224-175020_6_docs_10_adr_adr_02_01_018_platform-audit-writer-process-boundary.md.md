## Goal
Record the maintainer decision of 2026-12-24 as an approval-record amendment in ADR-018, for `REQ-006`. Plan: `plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md`.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: one new bullet in the approval-record list of ADR-018, after the existing `Current Decision Approval (amendment, 2026-12-09)` entry.
- ADR-018 is Accepted: the Decision Details, invariants and Verification stay unchanged.

## Assumptions
- The decision text is taken from the Plan's Background: lifecycle and telemetry records and the approval record of a non-side-effecting call become best-effort; records that belong to a side-effecting operation stay mandatory. The approval reference is the maintainer statement of the 2026-12-24 review session (no name recorded, as in the existing entries).
- UNK-01 (denied side-effecting approval) follows the `tool_exec` default and is stated as such, not as a separate decision.

## Design decisions
- Entry heading follows the existing pattern: `Current Decision Approval (amendment, 2026-12-24)`; the body says that Decision Detail 7 and INV-04 read as "audit-required means a record that belongs to a side-effecting operation", names the record types that become best-effort, and ends with `The decisions recorded above do not change.`

## Alternatives considered
- N/A: the amendment pattern is fixed by the existing entries.

## Implementation
### Target file
`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`

### Procedure
1. Read the existing amendment entries of 2026-12-04 (option C) and 2026-12-09 to copy their structure (`Approval Reference:` clause, scope sentence).
2. Add the new bullet after the last entry and before the next heading.

### Method
- Use the same bold prefix and sentence shape as the 2026-12-04 option C entry; do not edit any other line of the file.
- After editing, run the ADR checkers named under Validation plan; the front matter and Decision Details must not change (`git diff` shows one added bullet).

### Details
- Mention Plan `auditrec001` as the implementing plan in the `Approval Reference` clause, as the option C entry names Plan `auditsql003`.

## Compatibility considerations
- N/A: approval-record entry only; no decision, invariant or authority-model field changes.

## Security considerations
- The entry explicitly keeps INV-04 for side-effecting operations, so the fail-closed guarantee is not weakened.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py` and `uv run python tools/run_validation_gates.py` report no Fail.
- `git diff --stat` shows one added line group in this file only.

## Completion criteria
- The amendment entry exists with the approval reference, and no Decision Detail, invariant or Verification line changed.

## Out of Scope
- Editing any Decision Detail, adding a new decision, or changing the authority model.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the existing amendment entries and add the 2026-12-24 entry (`REQ-006`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 2 | Run the ADR checkers and `uv run python tools/run_validation_gates.py` (`rules/tool-gates.md`) | Completed | 20261224-184621 | 20261224-184621 |  |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175020
- **Related target files**: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`
