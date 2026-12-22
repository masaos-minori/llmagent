# Change-Impact Matrix in governance_05 covers four categories but the Change Impact Rule lists seven

## Priority
Medium

## Summary
Reconcile governance_05's Change Impact Rule (seven change categories) with its Change-Impact Matrix (four rows): command, deployment, and governance-policy have no matrix rows, so the approval column is undefined for them within that table.

## Background
`docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` Change Impact Rule step 1 lists seven categories: architecture, configuration, command, behavioral, deployment, governance-policy, documentation-only. The Change-Impact Matrix has rows only for Architecture, Config, Behavior, and Doc-Only. Approval for governance-policy changes is defined separately in the "Reading the Approval Required Column" table (Governance-class document change: Required), but command and deployment changes have no approval determination anywhere in the document, and all three missing categories have no impact ratings in the matrix.

## Problem
A command or deployment change reaches step 2's graph selection but has no approval outcome in the matrix; implementers and reviewers must guess whether RACI or Owner approval is required.

## Reason for Change
The matrix is presented as the approval model for governed changes; three of the seven categories it claims to classify are unresolvable.

## Implementation Intent
First confirm the owner's intent: is the matrix meant to cover all seven categories, or is it deliberately limited to four with the rest decided by the second table? If all seven, add Command, Deployment, and Governance-policy rows with impact ratings and approval values consistent with the second table (Governance-policy approval must agree with the Governance-class row that already says Required). If the subset is intentional, state the intended scope explicitly and say which existing row or table decides each omitted category.

## Target Files or Areas
- `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`

## Required Changes
- Obtain the maintainer's decision on matrix scope (all seven categories vs. documented subset).
- Add the three missing rows, or state the subset boundary and cross-reference the approval table.
- Ensure no contradiction between the matrix approval column and the second table for governance-policy.

## Constraints
- Per `skills/DESIGN.md` "Avoid implementation-reference duplication", do not restate the second table's rules inside the matrix; cross-reference instead.
- governance-class document change requires RACI approval per governance_05 itself.

## Acceptance Criteria
- Every category listed in Change Impact Rule step 1 has either a matrix row or an explicit statement that its approval is settled by the second table.
- The governance-policy approval value is identical in both tables.
- `uv run python tools/check_docs_consistency.py --domain governance` passes.

## Testing Expectations
Documentation-only: manual cross-check of the two tables and the seven categories; run the governance docs consistency check.

## Documentation Impact
The matrix table and its scope statement in governance_05; if a decision is newly recorded, the decision must be recorded as a Needs Confirmation resolution in the governance_03 inventory per governance_03's own rules.

## Out of Scope
- Changing the Change Impact Rule categories themselves.
- Changing the second approval table.
- Adding rows for hypothetical future categories.

## Dependencies
- Depends on a maintainer decision (currently `Needs confirmation`: intended matrix scope).

## Unresolved Questions
- Whether the four-row matrix is intentional with command/deployment/governance-policy decided by the second table, or an omission. Needs confirmation before implementation.

## AI Implementation Instruction
Do not invent impact ratings or approval values. This issue is blocked on the owner's scope decision; once decided, either fill the three rows with values the owner states or add the explicit scope statement, nothing else.

## Verification Results (2026-12-23, HEAD 8259fc6f7)
- Confirmed: step 1 lists seven categories; the matrix has four rows.
- Refuted: the second approval table cannot settle `command` or `deployment`. It covers only documentation, governance-class, and ADR edits. It settles `governance-policy` only.
- Refuted: a governance_03 Needs Confirmation record is required. No open NC entry exists for this question, and resolved entries are removed from the inventory.
- Decision (recommended, adopted per the owner instruction to proceed with recommendations): add no rows and invent no ratings. State below the matrix that a command change uses the Behavior row, a deployment change uses the Config row, and a governance-policy change takes its approval from the Governance-class row of the second table and has no impact ratings.
- Refuted: the acceptance command `check_docs_consistency.py --domain governance` cannot run; `governance` is not a `--domain` choice. Use `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `uv run python tools/run_validation_gates.py` instead.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003419
- **Related target files**: docs/00_governance/governance_05_change-impact-and-dependency-graphs.md
