## Goal
Move Decision Detail 19 under a new heading after Decision Detail 18 (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The Decision Detail 19 paragraph (line 111) and the area after Decision Detail 18.

## Assumptions
- Re-read the file before editing in case `ebauthz001` was applied first.

- Decision Detail 19 is one paragraph followed by a blank line and `### Restart semantics`; the `ebauthz001` Plan edits Decision Details 1 and 6 only.

## Design decisions
- Cut and paste one paragraph plus one heading.

## Alternatives considered
- Leaving 19 under Restart semantics: rejected in the Plan Design.

## Implementation
### Target file
`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Procedure
- Cut the Decision Detail 19 paragraph (from `19. **Sweep failure leaves the previous generation in force.**` to the end of that paragraph) together with its trailing blank line.
- After the paragraph of Decision Detail 18 and before `### Scope` insert `### Expiry sweep failure`, a blank line, the cut paragraph, and a blank line.

### Method
- Use Python or Edit with exact text copied from the file; do not retype the paragraph.

### Details
- Verify with `git diff --color-moved` that the paragraph text is identical.

## Compatibility considerations
- Documentation only; no Decision Detail wording, INV, or Approval Record bullet changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Decision Details ascend and Decision Detail 19 text is byte-identical.

## Out of Scope
- Everything else in the document.

- Wording, numbers, INV, Approval Record, ledger.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-130739_adrnxt003_adr013-dd19-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-131120_adrnxt003_adr013-dd19-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-131715
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
