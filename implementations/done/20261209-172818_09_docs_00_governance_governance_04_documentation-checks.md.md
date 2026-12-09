## Goal
Update the ADR Structure Check list for the optional heading and the approval record format check (`REQ-008`, `REQ-005`; `Plan`: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md)

## Scope
**Release unit**: adr-retention-cutover

## Assumptions
- Release unit adr-retention-cutover (Plan Phases 1 to 5): the Issue requires one commit, and Phase 1 alone fails `generate_adr_authority.py --check`. Run the static checks per row and the unit validation named in the last row of the unit (seq 12).
- Phase 4; after seq 1 (the check exists). Overlap judgment (Plan Step 8b, compatible): the RAG contract drift CI Plan (ragrem010) adds the row of a new checker to this file; this procedure edits only existing text of the three ADR tools. Re-read the file immediately before editing: a procedure of that Plan may already have added its row.
- The file had 11 commits in 30 days: re-read it before editing.

## Design decisions
- Add one bullet and amend one: keep the list's `(Error)` style and its order; do not describe the checker's code.

## Alternatives considered
N/A: two edits in one list.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure
1. In `### 10. ADR Structure Check (`check_adr_structure.py`)`, change the bullet `Section headings: only the headings of the ADR Section Header Standardization, in that order (Error)` to say that `Alternatives Considered` is optional and allowed only between `Rationale` and `Consequences`.
2. Add a bullet after the `## Status` value bullet: an Accepted ADR must carry a `### Approval Record` with non-empty `Approved By`, `Approval Date` (a `YYYY-MM-DD` date or the legacy `Not recorded` form), and `Approval Reference` bullets, none of them a placeholder (Error).
3. In `### 18. ADR Section Header Compliance`, no change unless the sentence that lists what the checker verifies needs the approval record named; keep the pointer to the generated mirror.

### Method
- Match the finding texts of seq 1 so the documented rule and the message agree; no code symbols.

### Details
- Do not edit the tool table of the checks document: a procedure of another Plan adds a row there.

## Compatibility considerations
Documentation only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_japanese.py`
- `uv run python tools/check_docs_consistency.py --domain deployment`

## Completion criteria
- The ADR Structure Check list names the optional heading and the approval record format check.

## Out of Scope
The tool table (another Plan); section 11 and later.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document as described in Implementation > Procedure/Method/Details | Completed | 20261209-174319 | 20261209-174332 | Step 2: structure ok; stale check clean; freshness unchanged; baseline: governance_04 not modified (overlap with another Plan judged compatible; re-read before editing) ; Files: docs/00_governance/governance_04_documentation-checks.md (section 10: optional heading, approval record format bullet) |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (Validation plan); the unit validation runs after seq 12 | Completed | 20261209-174332 | 20261209-175102 | release unit adr-retention-cutover docs checkers and consistency pass; Step 5/6 N/A (target is the document itself); unit validation after seq 12 ; end-of-unit run passed: docs checkers, five ADR checkers, generate_adr_authority.py --check, run_validation_gates.py; no ADR file changed |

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
- **Requirement ID**: `REQ-008`, `REQ-005`
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-172818
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
