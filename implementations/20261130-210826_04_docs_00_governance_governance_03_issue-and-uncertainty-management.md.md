## Goal

Close MCP-005 by removing its Part 1 entry (REQ-006, closing the known-issue record): Part 1 keeps no closed-status item, so a recorded resolution removes the entry, and the durable record of the decision stays in ADR-012's Approval Record.

## Scope
**Release unit**: decision record with its derived outputs

Plan row 4, Phase 2. Land in the same commit as procedure 03, which removes the ADR bullet that cites the same ID.

## Assumptions
- The removal is the whole entry: the `#### MCP-005` heading and its 17 fields, at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:174-193`; nothing is moved to another Part.
- Part 1 has no closing ID list, so `check_issue_inventory_conformance.py` has no closing-summary field to update (`check_closing_summary` returns nothing when no closing line exists).
- The file shrinks from 38712 B against its recorded ceiling 41548 B in `tools/_docs_size_exceptions.py`, so no size action is needed here.
- `tools/_docs_size_exceptions.py:152-154` (recorded as `:147` at HEAD `6836c63a2`, moved by commit `01543a92a`) still names MCP-005 inside a dated historical re-acceptance comment and stays as written; no checker resolves a known-issue ID outside `docs/`.

## Design decisions
- No replacement pointer is left in Part 1: the governance policy treats historical content removal as a separate later change, and a removed entry is not re-added as a stub.

## Alternatives considered
N/A: the Plan's AC-5 decides this; Part 1 has no status that could hold a resolved entry.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Delete the MCP-005 entry (`:174-193`) from Part 1, including its heading.

### Method
N/A: deletion only; neighbouring entries keep their order, which is the Part 1 ordering convention the checker reads.

### Details
- Do not renumber or reformat the surrounding entries; the 17-field sentence (`:51`) and the Part 1 rule (`:59-60`) apply to the remaining entries unchanged.

## Compatibility considerations
This is the highest-churn documentation file; the known-deviation sync and the inventory conformance check read it, so the matching ADR edit must be in the same change.

## Security considerations
N/A: inventory entry removal.

## Rollback considerations
N/A: revert the commit — revert together with procedure 03 to avoid a sync failure between them.

## Validation plan
- `uv run python tools/check_issue_inventory_conformance.py` — MCP-005 absent, field count and heading order pass.
- `uv run python tools/check_known_deviation_sync.py` — no ADR cites a removed ID.
- `rules/tool-gates.md` docs rows (`check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_japanese.py`).

## Completion criteria
MCP-005 no longer appears in Part 1, no remaining `docs/` file cites it, and the inventory and sync checks pass.

## Out of Scope
No other Part 1, Part 5, or Needs Confirmation entry changes; no edit of the ADR bullet (procedure 03) or of the historical comment in `tools/_docs_size_exceptions.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the MCP-005 entry from Part 1 | Pending | — | — | |
| 2 | Run the inventory and sync checkers | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (close the MCP-005 record by removing the Part 1 entry)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
