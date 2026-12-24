# Shrink ADR-019 and register it in the ADR document guide

## Priority
Low

## Summary
ADR-019 is mostly a time-dependent inventory, cites three dead-code modules that were later deleted, and is missing from `docs/10_adr/adr_00_document-guide.md`. Keep the rule, remove the inventory and revision-pinned measurements, and register the ADR.

## Background
- The decision is five short rules (2 KB or less leaf with exactly one production importer is a merge candidate; per-candidate owner approval and `uv run lint-imports`). The file is 427 lines (`wc -l`), mostly an inventory table with a scan revision.
- Adversarial verification result (corrects the first draft): only one of the three modules named in Decision 3 is gone. `ls scripts/agent/error_injection_service.py` fails (deleted), but `scripts/agent/tool_models.py` exists and has production importers (`rg -n "agent\.tool_models" scripts` finds `tool_round_completion.py`, `tool_runner.py`, `tool_preparation.py`), and `scripts/agent/workflow/validate.py` exists as the `python -m agent.workflow.validate` entry point that `deploy/deploy.sh` launches. So the Dead-code flags row for `agent/tool_models.py` (0 importers) is stale, not merely outdated by a deletion.
- Further defects found in `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`: the heading `## Implementation Notes` appears twice (lines 165 and 170 with the same paragraph); dated "Re-verified 2026-12-22/23/24" paragraphs and a HEAD-pinned verified inventory are history and measurements; the Completion Checklist says "Document Guides of related areas are not changed by this decision" while the guide lists ADR-017 and ADR-018 but not ADR-019 (`grep -c "_019_" docs/10_adr/adr_00_document-guide.md` prints 0).
- Decision 3 (names the three modules) and Decision 5 (inventory recorded with its scan revision) are decision text, so removing the inventory and the names changes approved text and needs the pending form; the 2026-12-20 approval covers "the decision set recorded above".
- The Current-Specification-Only Policy forbids history and dated measurements in active docs.

## Problem
Stale inventory and missing guide registration make the ADR unreliable and undiscoverable.

## Reason for Change
Documentation/code mismatch that misleads understanding only; not urgent.

## Implementation Intent
Remove the inventory and revision-dependent counts, keep the rule and its rationale, and register the ADR in the guide. Whether to withdraw ADR-019 is left to the next quarterly review. If wording only is changed, no new approval is needed; if a decision changes, use the pending form.

## Target Files or Areas
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
- `docs/10_adr/adr_00_document-guide.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (ledger entry for the pending amendment)

## Required Changes
- Drop the inventory tables, the dated re-verification paragraphs, and the scan-revision numbers; reword Decision 3 and Decision 5 so they no longer name modules or require a recorded inventory (pending amendment with a ledger entry).
- Remove the duplicate `## Implementation Notes` heading and update the Completion Checklist guide line.
- Add ADR-019 to the guide.

## Constraints
- Keep decisions 1, 2, 4 and INV-01/INV-02 semantically unchanged; wording of 3 and 5 changes only through the pending form.

## Acceptance Criteria
- No dated or revision-pinned measurement remains; guide lists ADR-019.
- `uv run python tools/check_docs_structure.py "docs/**/*.md"` and validation gates pass.

## Testing Expectations
Documentation checks only.

## Documentation Impact
ADR-019 and the ADR guide.

## Out of Scope
- Withdrawing ADR-019; performing any merge.

## Dependencies
- N/A: none (sibling check: `--grep "ADR-019"` found only the completed creation procedures).

## Unresolved Questions
- The ADR's benefit has not been measured: 不明.

## AI Implementation Instruction
Wording and structure only. Do not change the rule semantics.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095255
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `docs/10_adr/adr_00_document-guide.md`
