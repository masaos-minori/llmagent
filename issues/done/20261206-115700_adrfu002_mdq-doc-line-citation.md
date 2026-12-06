# Replace the stale governance line-number citation in the MDQ enforcement document

## Priority
Low

## Summary
`docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` cites a line number in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` that is past the end of that file. Cite the section by name instead, so the pointer does not go stale again.

## Background
Source: the ADR consistency review of 2026-12-06 (handoff note, no separate file). Evidence labels follow `skills/DESIGN.md`.

- `Operationally observed` (checker run): `uv run python tools/check_docs_consistency.py --domain mcp` reports that `mcp_05_05_mdq-enforcement-and-lockdown.md` cites `docs/00_governance/governance_03_issue-and-uncertainty-management.md:694` while the file has fewer lines (562 at the time of writing). It is reported as a warning (stale line-number citation).
- `Documentation only`: the citation is attached to the phrase "Exception Record Fields shape" in the "Handling False Positives" section. The governance document has a section with exactly that heading (`### Exception Record Fields`).
- The citation was already past the end of the file before the ledger entries were closed during the 2026-12-06 review, so those closures did not cause it.

## Problem
A line-number citation to a document that is edited often goes stale, and this one already points to nothing. A reader following it cannot find the record shape the sentence refers to.

## Reason for Change
It is a non-blocking consistency fix that removes a standing checker warning. There is no operational trigger, so it is Low.

## Implementation Intent
Cite the governance section by its heading name rather than by a line number, keeping the sentence otherwise unchanged. Apply the same replacement to any other line-number citation of a governance document found by the same search, and report, not edit, anything outside the MCP documents.

## Target Files or Areas
- `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` ("Handling False Positives")

## Required Changes
- Replace the `governance_03...md:694` citation with a reference to the `Exception Record Fields` section of that document.
- Search `docs/22_mcp/` for other `governance_*.md:<number>` citations and replace each the same way.
- Confirm the `--domain mcp` warning for this file is gone.

## Constraints
- Documentation follows `skills/DESIGN.md` "Docs content policy": no source-code line numbers.
- Documents are written in English.

## Acceptance Criteria
- `mcp_05_05_mdq-enforcement-and-lockdown.md` contains no line-number citation of a governance document and names the `Exception Record Fields` section instead.
- `uv run python tools/check_docs_consistency.py --domain mcp` no longer reports the stale line-number citation for this file.
- The docs checkers pass for the changed file.

## Testing Expectations
Documentation-only. Run `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` and `uv run python tools/run_validation_gates.py`; report exact results.

## Documentation Impact
Yes, limited to the citation in `mcp_05_05_mdq-enforcement-and-lockdown.md` (and any identical citation found in `docs/22_mcp/`). No other content changes.

## Out of Scope
- Changing the exception-record policy or the governance document.
- Editing the other warning from the same checker run (see `issues/` for its own item).
- Documents outside `docs/22_mcp/`.

## Dependencies
N/A: none. No open issue or plan targets this document; the earlier procedures that touched it are archived under `implementations/done/`.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Edit only the citation and any identical line-number citation in `docs/22_mcp/`. Use the section name, not a line number. Do not change the policy text. Run the docs checkers and report exact results.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261206-115700
- **Related target files**: `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`
