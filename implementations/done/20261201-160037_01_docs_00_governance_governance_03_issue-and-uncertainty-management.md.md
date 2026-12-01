## Goal

Restore the AAL-042 entry to the six sanctioned fields by deleting its extra `Implementation status` bullet (REQ-001), so the inventory conformance checker exits 0 on the governance register (REQ-002) while ADR-006's citation of the entry continues to resolve (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Plan row 1, `Implementation steps` Phase 1. Single-line deletion in one documentation file; no deploy step.

## Assumptions
- The change is exactly one line: the bullet at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:652`. The entry heading at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:644` and its six field bullets at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:646-651` stay, and the blank line at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:653` before the `## Resolution Rules` heading at `:654` is left as it is.
- The count the checker applies is 6 through `required_by_part` in `tools/check_issue_inventory_conformance.py:322`, but the governing rule text is Part 5's Entry Fields rule at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:436`; `parse_entries` (`tools/check_issue_inventory_conformance.py:117`) has no Part 5 branch, so this entry keeps `part = "Part 4"` and is judged against 6. The Plan's original text attributed the rule to Part 4's Entry Template; corrected 2026-12-01 at HEAD `d98b49c1a`, the required change is unchanged.
- No rule anywhere requires an implementation pointer on an approved entry: `grep -rn "Implementation status" docs/ tools/ skills/ rules/` matches only this bullet (checked 2026-12-01), so removing it does not break a documented field requirement or a checker.
- The information the bullet carries is not lost: the implementation pointers are recorded by the adrr004 plan's archived traceability (`plans/done/20261128-182251_adrr004_eventbus-retention-replay.md`), the approval itself stays in the entry's Approver and Date fields at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:649-650`, and ADR-006 cites the entry from its Approval Record section at `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:361` (section heading at `:346`).
- Size ceiling: `tools/_docs_size_exceptions.py:189` records 42172 for this file; the file is 40089 B at HEAD `d98b49c1a` and the change only shrinks it, so no exception update is needed.
- Baseline at HEAD `d98b49c1a` (checked 2026-12-01): the conformance checker's only finding is this entry, reported at `:644`; `check_docs_content_policy.py` has one pre-existing warning at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`. AC-002 and AC-003 are read as "no new finding", not as a clean run.
- Non-blocking `Needs confirmation` (UNK-01): no rule states who closes a Follow-up Work Item registered by another procedure; this procedure assumes the implementing phase closes the row at `implementations/done/20261130-103056_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md:253`, and records that as its step 1 note.

## Design decisions
- Repair the entry instead of extending the six-field rule (maintainer decision, 2026-11-30): extending the rule would change the entry shape for every ledger entry.
- Keep the entry rather than remove it: ADR-006 cites AAL-042, and `tools/check_adr_structure.py` requires every cited ID to have an entry, so only the extra bullet is deleted.

## Alternatives considered
N/A: the maintainer decided entry repair on 2026-11-30; removing the whole entry would break the citation `tools/check_adr_structure.py` checks.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- In `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, delete the single field bullet at line 652, the AAL-042 entry's `Implementation status` bullet. No other line in the file changes.

### Method
N/A: deletion of one bullet inside an existing entry; no reformatting, no renumbering, no relocation of the pointers to another Part, and no replacement pointer is left in the entry.

### Details
- Do not touch the remaining six field bullets or the blank line that separates the entry from the `## Resolution Rules` heading at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:654`: the Part 5 Entry Fields rule at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:436` fixes the entry shape at six fields, and the entry must keep its heading so the ADR citation resolves.
- Do not rewrite the Approver, Date, or Scope wording: this procedure removes a field, it does not restate an approval.

## Compatibility considerations
The file is read by `tools/check_issue_inventory_conformance.py` (CI: `.github/workflows/governance-docs-consistency.yml`) and by `tools/check_adr_structure.py`; both must pass after the deletion. No runtime code or deployment reads the register.

## Security considerations
N/A: documentation edit in a governance register.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_issue_inventory_conformance.py` — exit 0; the AAL-042 finding is gone and no other entry is reported (AC-002).
- `uv run python tools/check_adr_structure.py` — no broken AAL citation for ADR-006 (AC-003).
- `rules/tool-gates.md` docs rows for the changed file: `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_needs_confirmation_inventory.py`, `uv run python tools/check_docs_japanese.py` — no new finding (AC-003); the pre-existing `22_mcp` warning stays.
- Diff scope: `git diff` shows only the deleted bullet (AC-001).
- Close the Follow-up Work Item row that registered this repair (UNK-01, `implementations/done/20261130-103056_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md:253`).

## Completion criteria
The AAL-042 entry holds exactly six field bullets; the conformance checker exits 0; ADR-006's citation still resolves; the diff is the deletion of that one bullet and nothing else.

## Out of Scope
No change to `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, to the Part 5 or Part 4 entry-field rules, to any checker under `tools/`, or to the adrr004 plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `Implementation status` bullet from the AAL-042 entry | Completed | 20261201-161944 | 20261201-162147 | closing this row closes the Follow-up Work Item at `implementations/done/20261130-103056_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md:253` (UNK-01) Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md; stale check clean; Step 3b correction: Source plan archived at plans/done/; closing UNK-01 row at implementations/done/20261130-103056_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md:253 |
| 2 | Run the validation gates named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261201-162147 | 20261201-162147 | documentation-only; conformance checker exit 0, check_adr_structure clean, docs gates pass (pre-existing 22_mcp warning unchanged), stale check clean; no test run, coverage N/A; row numbering differs from template (row 2 = validation, maps to template row 3) |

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
- **Requirement ID**: `REQ-001` (restore the AAL-042 entry to the six sanctioned fields), `REQ-002` (the conformance checker exits 0), `REQ-003` (the ADR citation chain stays intact)
- **Source issue**: issues/done/20261130-205321_govdocs004_aal-042-field-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-212536_govdocs004_aal-042-field-count.md` (archived at execution time: `plans/done/20261130-212536_govdocs004_aal-042-field-count.md`; corrected 2026-12-01 in the Step 3a adversarial verification at HEAD `16203a6b0`)
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-160037
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
