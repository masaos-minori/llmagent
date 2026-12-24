# Replace personal names in ADR approval records with roles

## Priority
Low

## Summary
Two ADR approval bullets name a person instead of a role, against the role-only recording rule.

## Background
- `rg -n "Masao Sugimoto" docs/10_adr/*.md` finds one bullet each in `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` (amendment bullet near line 478) and `docs/10_adr/adr_02_07_016_adr-authority-model.md` (amendment 2026-11-20, near line 170), written as "Masao Sugimoto (repository owner)".
- The role-only rule was introduced in commit 15f4e5624 (2026-10-07), so these records are not grandfathered.
- `tools/check_adr_preservation.py` reports a change to approval text as an error unless an expected change is declared.

- Adversarial verification result (narrows the first draft): `tools/check_adr_preservation.py` reports a difference in the `## Approval` section as an ERROR in every case (its `--expect-change` option names item prefixes and no marker exempts the Approval section), so the tool cannot pass for this edit and is not an acceptance gate here; the check is a self-review aid for shortening changes (`rules/tool-gates.md`). The role-only rule is stated in `docs/00_governance/governance_01_documentation-policy.md` ("Approval records identify people by role (for example `repository owner`), never by personal name"). No other document under `docs/` contains the name (`rg -n "Masao Sugimoto" docs`), and no existing tool detects personal names in approval bullets (`rg -n -i "personal name|reviewer name" tools/*.py` finds none).

## Problem
Personal names in permanent records conflict with the policy and the RACI model (the repository owner as the role).

## Reason for Change
Policy consistency; also prevents the pattern from spreading.

## Implementation Intent
Rewrite to "the repository owner" (role). Editing approval text needs the owner's go-ahead and the checker's expected-change option. Consider adding a checker rule that flags personal names in approval bullets (optional, a separate decision).

## Target Files or Areas
- The two ADR files above; `tools/check_adr_structure.py` (only if the optional rule is adopted)

## Required Changes
- Replace the name with the role in both bullets.
- Review the change with `git diff` to confirm only the name token changed (the preservation checker cannot pass for an Approval edit).

## Constraints
- Meaning and date of the approvals must not change. Owner confirms the edit.

## Acceptance Criteria
- `rg -n "Masao Sugimoto" docs` returns no match; `git diff` shows only the name token replaced; `uv run python tools/check_adr_structure.py` and `tools/run_validation_gates.py` pass.

## Testing Expectations
Documentation checks only; if the optional rule is added, a unit test for it.

## Documentation Impact
Two ADR Approval Records.

## Out of Scope
- Other directories' author fields; git history.

## Dependencies
- Coordinate with issues/20261224-095251_adrrev003_owner-approval-aal-backup.md (same ADR-003 Approval Record).

## Unresolved Questions
- Whether to add an automated check for personal names: 不明.

## AI Implementation Instruction
Replace only the name token. Do not modify approval dates or wording otherwise.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095256
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_07_016_adr-authority-model.md`
