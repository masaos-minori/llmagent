# Implementation Procedure: docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md

## Goal
- Editorial pass on this ADR: split the confirmed long prose paragraphs at sentence boundaries without changing
  meaning, and remove implementation-history wording only where governance does not require it (`REQ-003`,
  `REQ-005`, `REQ-006`, `REQ-007`). No fixed line-number reference and no heading-depth defect exists here.
  Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md` on this file:
  sequencing dependency — this pass runs after that Plan's ADR row is implemented and may not reverse the Summary
  and Boundaries wording it establishes.
- The Issue's long-paragraph list is a subset: 38 single-line prose paragraphs over 200 characters were re-verified
  on 2026-12-02, including `:34`, `:36`, `:48`, `:55`, `:65`. Three of them are table rows (`:255`, `:257`, `:260`)
  excluded by `REQ-003`'s no-table rule, so `AC-003` applies to prose only.
- The `Retired Decision` section and the Decision Records section are governance-required history and are not
  targets (`REQ-005`).
- Defect lines may move after the preceding plan's rewrite; apply each requirement to the content present at
  implementation time (Plan Assumptions, UNK-01).

## Design decisions
- Formatting-only edits: no contract term, state code, error code, classification, or decision number is altered,
  and no paragraph is reworded (`Plan Out-of-Scope`).

## Alternatives considered
N/A: editorial pass with no technical meaning change; no design alternative.

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
- Re-run the Step 2 searches on this file and record which confirmed defects remain (step 1).
- Split the confirmed prose paragraphs at sentence boundaries (step 2). No typo or fixed line-number reference is
  present, so `REQ-001` and `REQ-002` are no-change for this file.

### Method
- Evidence locations at verification time (2026-12-02): `:34`, `:36`, `:48`, `:55`, `:65` and the remaining
  over-200-character prose lines; table rows are skipped.
- Read `docs/00_governance/governance_03_issue-and-uncertainty-management.md` before removing any wording, to bound
  what governance requires (`REQ-005`); do not modify that file.

### Details
- Split at sentence boundaries only; keep code blocks, tables, and front matter as they are (`REQ-003`).
- Report the disconfirmed claims for this file (joined links, heading depth) as no-change (`REQ-006`).

## Compatibility considerations
- The corrected wording of the routing-authority plan's ADR row must stay intact; review each diff hunk against
  that plan's wording decisions (Plan Risk, AC-004).
- Cross-document anchors and generated guard blocks are preserved (`REQ-007`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
  — pass (Validation plan row for this file, REQ-007).
- `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass on the
  changed file (`rules/tool-gates.md` docs rows).
- Before/after search for over-200-character prose lines and `(new)` wording: no confirmed defect remains in prose
  paragraphs (REQ-003, REQ-005).
- Re-run the joined-link and heading-depth searches; report as no-change (REQ-006).

## Completion criteria
- No prose paragraph over 200 characters remains; no fixed line-number reference remains (AC-002, AC-003).
- No governance-required history was removed and no contract term changed (AC-004).
- Disconfirmed claims are reported as no-change and all validation commands pass (AC-005).

## Out of Scope
- Any table row, code block, or front-matter reformatting.
- The ADR Decision Records and `Retired Decision` sections.
- Any file other than this Plan's four target files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | includes the step 1 re-verification |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-003` (long paragraphs), `REQ-005` (history wording, governance-bounded), `REQ-006`
  (disconfirmed claims reported), `REQ-007` (preservation and gates)
- **Source issue**: `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-155044
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
