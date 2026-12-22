# Fix stale line-number citations in governance_03 entries and the governance_01 identifier example

## Priority
Medium

## Summary
Re-anchor six stale line-number citations in governance documents to their current source lines. All cited files exist; only the line numbers have drifted.

## Background
Adversarial verification against current source on 2026-12-23 confirmed the following drift (claimed -> actual at current HEAD):
- governance_03 NC-013 and NC-014: Line Number 121 in `docs/23_agent/agent_11_01_memory-overview-and-modes.md`. Line 121 is an in-memory-index limitation paragraph unrelated to the NC questions; the "Needs confirmation" inline marker no longer exists in the file; the cited section "Known Limitations / Unresolved Issues" starts at L128.
- governance_03 NC-015: Line Number 293 in `docs/00_governance/governance_01_documentation-policy.md`; the cited section heading "### ADR Acceptance Evidence Standard" is at L297.
- governance_03 NC-022: Line Number 72 in `rules/toolchain.md`; the measurement paragraphs are at L61-L65.
- governance_03 MCP-003: cites `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:73` for Decision Group 2 item 7; item 7 is at L76 (L73 is item 4).
- governance_03 SHARED-003: cites `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:139/:140/:143` for DD-23/DD-24/DD-27 and `:421` for the Approval Record; actual lines are 140/141/144 and the Approval Record heading is at 407.
- governance_01 L399 identifier examples: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:224` (do-not-renumber rule is at L226) and `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:169` (`INV-09 is not used.` is at L176).
Line-number citations in governance documents are not validated by any tool: `tools/check_needs_confirmation_inventory.py` checks marker/inventory correspondence only, and `tools/detect_stale_references.py` parses procedure files, not docs. The tool gap is tracked by issues/20261223-003420_gov006_nc-line-number-validation.md and is out of scope here.

## Problem
Six cited line numbers resolve to wrong content or to content that no longer exists at the cited location, so a reader following a governance citation lands on an unrelated paragraph.

## Reason for Change
These citations are the evidence anchors for open NC/Known-Issue entries; stale anchors weaken the inventory's traceability and will keep drifting unless a validator is added (see issues/20261223-003420_gov006_nc-line-number-validation.md).

## Implementation Intent
Re-anchor each citation to the current line that carries the stated statement within the cited section. For NC-013/NC-014, re-anchor to the statement lines inside the "Known Limitations / Unresolved Issues" section; do not add an inline "Needs confirmation" marker back to `agent_11_01` (marker policy is decided in issues/20261223-003420_gov006_nc-line-number-validation.md). Keep every citation as `file:line` format per governance conventions.

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (NC-013, NC-014, NC-015, NC-022, MCP-003, SHARED-003 entries)
- `docs/00_governance/governance_01_documentation-policy.md` (L399 identifier example)

## Required Changes
- Update the Line Number fields of NC-013, NC-014, NC-015, NC-022 to current lines.
- Update the MCP-003 source citation from `:73` to the actual item 7 line (`:76`).
- Update the SHARED-003 citations from `:139/:140/:143/:421` to `:140/:141/:144/:407`.
- Update the governance_01 L399 example citations from `:224` to `:226` and from `:169` to `:176`.

## Constraints
- Only line numbers change; no entry wording changes.
- Re-anchoring must be re-measured at the HEAD at implementation time, since lines drift again between verification and execution.
- governance-class document change requires RACI approval per governance_05.

## Acceptance Criteria
- Each corrected citation resolves to the line containing the quoted statement at implementation-time HEAD.
- `uv run python tools/check_needs_confirmation_inventory.py` still exits 0 after the edits.
- `uv run python tools/check_docs_consistency.py --domain governance` passes.

## Testing Expectations
Documentation-only: manual re-verification of each corrected citation against the source file at execution time, plus the governance docs consistency check and the NC inventory check. Regression coverage via a line-number validator is handled by issues/20261223-003420_gov006_nc-line-number-validation.md.

## Documentation Impact
Corrections are in the governance documents themselves; no other documents cite these line numbers.

## Out of Scope
- Adding line-number validation to any tool (issues/20261223-003420_gov006_nc-line-number-validation.md).
- Deciding whether open NC entries must have inline markers in their source docs (issues/20261223-003420_gov006_nc-line-number-validation.md).
- Re-verifying tool-file line citations in governance_04 (`check_compat_shims.py:299-302/:493/:555/:577`), which were verified correct on 2026-12-23.

## Dependencies
- Related to issues/20261223-003420_gov006_nc-line-number-validation.md; this issue fixes the current values, issues/20261223-003420_gov006_nc-line-number-validation.md prevents future drift. No execution order dependency.

## Unresolved Questions
- Whether the Line Number field convention for NC entries means "line of the inline marker" or "line of the statement within the section" when the inline marker was intentionally removed (NC-013/NC-014 have no marker in their source file). Needs confirmation; the checker currently accepts both.

## AI Implementation Instruction
Re-measure each cited file at execution-time HEAD before editing; do not copy the numbers from this issue blindly if the files have moved. Change only citation values, not entry prose.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003417
- **Related target files**: docs/00_governance/governance_03_issue-and-uncertainty-management.md, docs/00_governance/governance_01_documentation-policy.md
