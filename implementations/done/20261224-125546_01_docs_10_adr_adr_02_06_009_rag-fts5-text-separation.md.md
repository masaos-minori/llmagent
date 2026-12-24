## Goal
Merge Decision Detail 10 into 5, restate 4 as non-normative, explain the INV numbering, and add the pending bullet (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Decision Details 4, 5, 10; the line `INV-09 is not used.`; the end of the Approval Record bullets.

## Assumptions
- Decision Detail 5 reads `For English, code, and text not subject to normalization, normalized_content = NULL, falling back to content.`; INV-04 already includes Markdown heading chunks.

- No document outside ADR-009 cites an ADR-009 Decision number (checked at plan time).
- The ledger ID is the next unused number after those already added (AAL-052 is used by the ADR-017 Plan, so this Plan uses AAL-053 unless the file shows otherwise).

## Design decisions
- Keep all Decision Detail numbers; Decision Detail 10 becomes a pointer.

## Alternatives considered
- Renumbering Decision Details: rejected in the Plan Design (no benefit while the invariant gap remains).

## Implementation
### Target file
`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

### Procedure
- Decision Detail 5: append `, including Markdown heading chunks` before `, `normalized_content = NULL``-clause end, so it reads `For English, code, and text not subject to normalization, including Markdown heading chunks, `normalized_content = NULL`, falling back to `content`.`
- Decision Detail 10: replace the text by `Merged into Decision Detail 5; the number is kept so that existing references stay valid.`
- Decision Detail 4: replace by `Japanese text may be normalized by Sudachi or a similar tool; the choice of tool is outside this decision (Out of Scope).`
- Replace the line `INV-09 is not used.` by `INV-09 is not used; Decision Detail numbers and invariant numbers are therefore not aligned.`
- After the last `Current Decision Approval` bullet add `- **Current Decision Approval (pending)**: ADR-009 Decision Details 4, 5, and 10 are reworded without changing any rule or invariant, and the invariant numbering note is added; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-053.` (the ID created by document 02).

### Method
- Use Edit per item; read each target first. Do not touch INV statements.

### Details
- If the `Current Decision Approval` bullets of ADR-009 use a different label, copy the label of the last bullet.
- `check_adr_preservation.py` errors on Approval changes; review the diff by hand.

## Compatibility considerations
- Documentation only; INV IDs, titles, and Approval Record bullets stay.

## Security considerations
N/A: no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_adr_invariant_matrix.py`

## Completion criteria
- Each rule is stated once, Decision Detail 10 is a pointer, and the pending bullet exists.

## Out of Scope
- Invariant IDs and statements.

- Normalization behavior, schema, INV statements, and Approval Record bullets other than the one new pending bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Source issue**: issues/20261224-122336_adrimp004_adr009-decision-cleanup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122820_adrimp004_adr009-decision-cleanup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-125546
- **Related target files**: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
