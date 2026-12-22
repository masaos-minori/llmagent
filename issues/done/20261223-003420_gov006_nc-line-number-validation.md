# check_needs_confirmation_inventory.py does not validate the Line Number field of its entries

## Priority
Medium

## Summary
Add Line Number validation to `tools/check_needs_confirmation_inventory.py` so stale `Line Number` values in the governance_03 inventory are detected, and decide the marker-presence policy for open entries.

## Background
The tool's documented checks are three: resolved entries whose source file still carries an inline marker, inline markers with no inventory entry, and the entry-field-count contradiction. Its source contains no line-number validation, and a run against the current repository exits 0 while several entries carry stale Line Numbers (NC-013/NC-014 cite `agent_11_01` L121 where the section begins at L128 and no inline marker exists; NC-015 cites governance_01 L293 vs L297; NC-022 cites `rules/toolchain.md` L72 vs L61-L65). Current stale values are being fixed by issues/20261223-003417_gov003_stale-line-citations.md, but nothing prevents future drift. Additionally, open entries whose source files have no inline marker at all (NC-013/NC-014, confirmed by a case-insensitive search of `docs/23_agent/agent_11_01_memory-overview-and-modes.md`) pass, which is consistent with the tool's documented failure modes but is an unstated policy choice.

## Problem
Line-number citations in the centralized inventory drift without detection, so the inventory's traceability degrades invisibly; the exit-status contract cannot report it because no check exists.

## Reason for Change
The inventory is defined as the single centralized tracking place for Needs confirmation items; unvalidated anchors make the tracking untrustworthy over time. Validation is the only way to keep the corrected values from drifting again after issues/20261223-003417_gov003_stale-line-citations.md.

## Implementation Intent
Add a per-entry check that the cited Line Number resolves to a line within the entry's cited Section (and, pending the policy decision below, contains or is near the entry's statement). Report as a warning per the tool's documented exit-status contract (detection mode, warnings do not change the exit status); promote to ERROR only if the maintainer decides line drift should gate. Keep the existing three checks unchanged.

## Target Files or Areas
- `tools/check_needs_confirmation_inventory.py`
- Existing tool tests under `tests/tools/` for this checker (pattern to follow)
- `tools/TOOL_DESCRIPTIONS.md` (the tool description entry, kept in sync by `check_tool_descriptions_sync.py`)
- `docs/00_governance/governance_04_documentation-checks.md` (section 3 check list)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (Line Number rule for Part 2 entries)

## Required Changes
- Implement Line Number validation against the source file content at run time.
- Decide, with the maintainer, whether entries without an inline marker in the source file (open, inventory-only entries such as NC-013/NC-014) are valid by policy; encode the decision as a warning if invalid, or document inventory-only entries as valid.
- Update the tool's docstring check list to reflect the added check.

## Constraints
- Exit-status contract: existing design deliberately keeps warnings non-gating; any change to gating requires an explicit maintainer decision, not implementation convenience.
- Must not flag the definitional/table-cell uses excluded by `_is_definitional_mention`.
- Keep runtime cost low (the checker runs per docs-consistency gate).

## Acceptance Criteria
- A deliberately stale Line Number in a test fixture is reported as a warning.
- The checker exits 0 on the corrected inventory after issues/20261223-003417_gov003_stale-line-citations.md is implemented.
- `uv run python tools/check_tool_descriptions_sync.py` passes.
- Existing tests for the checker continue to pass.

## Testing Expectations
Unit tests under `tests/tools/` following the existing checker test pattern: stale line fixture, valid line fixture, section-mismatch fixture, inventory-only entry fixture (pending the marker-policy decision). Run the full governance docs consistency workflow path that executes this checker.

## Documentation Impact
The tool docstring and `TOOL_DESCRIPTIONS.md` gain the new check description. If the marker-presence policy is newly decided, that decision must be recorded in the governance_03 inventory per governance_03's rules.

## Out of Scope
- Fixing the current stale values (issues/20261223-003417_gov003_stale-line-citations.md).
- Adding line-number validation to other tools.
- Changing the exit-status contract.

## Dependencies
- Related to issues/20261223-003417_gov003_stale-line-citations.md; no execution-order dependency, but its acceptance run must use the post-fix inventory.

## Unresolved Questions
- Warning vs ERROR for line-number drift, given the documented detection-mode contract. Needs confirmation.
- Whether open entries without an inline marker in the source doc are policy-valid (inventory-only entries) or must carry a marker. Needs confirmation.

## AI Implementation Instruction
Follow the tool's existing Issue/report_and_exit structure and the warning/error classification already in the file; do not make warnings exit non-zero. Add tests before implementation per the repository test pattern for checker tools.

## Verification Results (2026-12-23, HEAD 8259fc6f7)
- Confirmed: no code reads `Line Number`; the checker exits 0 with "No issues found" on the stale inventory.
- Refuted: "documented checks are three" describes the docstring only; `main()` runs seven check functions.
- Corrected path: the description file is `tools/TOOL_DESCRIPTIONS.md`. Tests exist at `tests/tools/test_check_needs_confirmation_inventory.py`.
- Added impact: governance_04 section 3 lists the checks and must gain the new one.
- Found, out of scope: `main()` passes `docs/00_governance` to `check_stale_resolved_markers`, whose flat `glob("*.md")` then resolves only governance source files. The new check must not reuse that lookup.
- `Section` values are not always heading text: `Decision > item 14 (...)`, `... > 2. Type check (...)`. The check must match the leading path segments that are headings and ignore fenced code blocks.
- Decisions (recommended, adopted per the owner instruction to proceed with recommendations): line drift is a WARNING (exit status unchanged); inventory-only entries without an inline marker are valid.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003420
- **Related target files**: tools/check_needs_confirmation_inventory.py, TOOL_DESCRIPTIONS.md
