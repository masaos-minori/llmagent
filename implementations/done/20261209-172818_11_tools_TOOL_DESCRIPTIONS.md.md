## Goal
Update the descriptions of the three changed ADR tools (`REQ-008`; `Plan`: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md)

## Scope
**Release unit**: adr-retention-cutover

## Assumptions
- Release unit adr-retention-cutover (Plan Phases 1 to 5): the Issue requires one commit, and Phase 1 alone fails `generate_adr_authority.py --check`. Run the static checks per row and the unit validation named in the last row of the unit (seq 12).
- Phase 5; after seq 1, 3, 5. Three Frozen Plans target this file (the RAG contract drift CI Plan adds a row, the memory docs gate regeneration Plan updates the `check_docs_consistency.py` row, and this one edits the three ADR rows): compatible, no row is shared. The file had 125 commits in 30 days: re-read it immediately before editing and change only the rows below.
- Two of the rows cite `governance_01:341`, a line number that row 7 makes stale; replace it with a name-only citation.

## Design decisions
- Edit each row in place and keep its column structure; describe behavior, not code.

## Alternatives considered
N/A: six row edits.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Summary row of `check_adr_structure.py`: add the optional `Alternatives Considered` heading and the approval record format of an Accepted ADR.
2. Detail row of `check_adr_structure.py`: in item (c) say that `Alternatives Considered` is an optional heading between `Rationale` and `Consequences`; add the approval record format check as a new lettered item with its Error condition.
3. Summary and detail rows of `check_adr_preservation.py`: add the opt-in history-cleanup marker (the removal of `## Alternatives Considered` is accepted only when the new text carries the marker; `## Approval`, Known Deviations, Decision, and invariants stay protected) and replace the `governance_01:341` citation.
4. Summary and detail rows of `generate_adr_authority.py`: say that the mirrored list includes the optional heading and that the constants are `_REQUIRED_HEADINGS`, `_OPTIONAL_HEADINGS`, and `_CONDITIONAL_HEADINGS`.

### Method
- Match the finding and heading wording of seq 1, 3, and 5; `check_tool_descriptions_sync.py` requires every tool row to exist, which is unchanged.

### Details
- Rows at plan time: summary rows 108, 118, 176; detail rows 273, 280, 290. Locate them by the tool name in the first cell.

## Compatibility considerations
Documentation only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_japanese.py`

## Completion criteria
- The six rows describe the new behavior; no stale line citation remains in them.

## Out of Scope
Rows of other tools, including the row that another Plan adds or updates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document as described in Implementation > Procedure/Method/Details | Completed | 20261209-174413 | 20261209-174438 | Step 2: structure ok; stale check clean; freshness unchanged; baseline: TOOL_DESCRIPTIONS.md not modified (3-Plan overlap judged compatible; re-read before editing) ; Files: tools/TOOL_DESCRIPTIONS.md (six rows of check_adr_structure, check_adr_preservation, generate_adr_authority; stale governance_01:341 citation removed) |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (Validation plan); the unit validation runs after seq 12 | Completed | 20261209-174438 | 20261209-175102 | release unit adr-retention-cutover check_tool_descriptions_sync, docs quality and content policy pass; unit validation after seq 12 ; end-of-unit run passed: docs checkers, five ADR checkers, generate_adr_authority.py --check, run_validation_gates.py; no ADR file changed |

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
- **Requirement ID**: `REQ-008`
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-172818
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
