# Relax the ADR retention policy for Alternatives Considered and approval history while keeping approval state

## Priority
Medium

## Summary
Revise the ADR retention rules in `docs/00_governance/governance_01_documentation-policy.md` and the checkers and documents that mirror them. The ADR keeps the current decision, rationale, invariants, failure policy, verification and the current approval state. Detailed alternatives and approval history stop being mandatory content. The boundary between approved and pending decisions must not be weakened.

## Background
- The Current-Specification-Only Policy in `governance_01` still lists Alternatives Considered, Approval Record and Withdrawn ADRs as content that is always retained (Evidence: Explicit in docs, `governance_01` around line 47 and the Retain row around line 360).
- The `ADR Acceptance Evidence Standard` wording is referenced from 18 files: `governance_01`, `governance_05` and 16 ADRs (Evidence: Explicit in docs, `rg -l` result).
- `tools/check_adr_structure.py` holds the required and conditional heading constants, and `tools/generate_adr_authority.py` generates the header-list mirror inside `governance_01`; CI runs it with `--check` (Evidence: Explicit in code).
- `tools/check_adr_preservation.py` reports ERROR when `## Approval`, Known Deviations, H2 headings or invariants change (Evidence: Explicit in code).
- `tools/_adr_authority_core.py` already gives Withdrawn ADRs no authority (Evidence: Explicit in code). ADR-010 is Withdrawn and is referenced from 10 places (Evidence: Explicit in docs).
- The repository has no pull-request review flow: work is committed directly on master. A commit or merge is therefore not approval evidence, so the retention change cannot move approval evidence to Git or PR history (Evidence: Operationally observed; user instruction recorded in project memory).
- An earlier issue, `issues/done/20260831-191101_govdocs003_missing_approval_record_across_adrs.md`, made missing approval records a merge blocker. It must not be undone by this change.
- The adversarially verified work instruction was reviewed with the owner on 2026-12-07. The owner confirmed decisions D1 to D6 below, taking the recommended option for each.

## Problem
Mandatory Alternatives Considered and detailed approval-history content makes ADRs long and costly to keep current. A direct move of that history to Git or PR is not possible, because Git history does not prove approval. Removing required headings without updating the checkers would break CI, and loosening the preservation checker without a design would disable its protection of decisions and invariants.

## Reason for Change
The policy and its checkers must change together, in one commit, so the documents and the gates never disagree. The change is not time-critical, but the current rules force new ADRs to carry content that no longer serves the current specification.

## Implementation Intent
Confirmed decisions (owner, 2026-12-07):
- D1 Approval evidence: keep a minimal record in the ADR `## Approval` section (decision, approver role, date, result), cross-referenced with the approval ledger in `governance_03`. Introduce no external dependency. Git and PR history are never evidence.
- D2 Existing task-level approvals: grandfather the 17 existing ones as valid. Mark any that cannot be traced as `Needs confirmation`. Apply the new standard to new approvals. Do not create evidence that never existed.
- D3 Preservation checker: allow history cleanup only where an explicit in-ADR marker declares it. Decision, invariants and `## Approval` stay protected in every case.
- D4 Alternatives Considered: change from required to optional; do not forbid it. Do not rewrite existing ADRs in bulk. Alternatives that justify the current decision move into Rationale.
- D5 Withdrawn ADRs: keep the files and the Index minimal reference. Deleting them, and resolving ADR-010's 10 references, is a separate follow-up issue.
- D6 Process: run the standard issue, plan, procedure, implementation pipeline. This issue does not rewrite ADR bodies.

Order of work inside the single commit: checkers first, then the generated mirror, then `governance_01`, then dependent documents, then tests. Pending amendment rules and the AAL correspondence are kept as they are.

## Target Files or Areas
- `docs/00_governance/governance_01_documentation-policy.md` (Current-Specification-Only Policy, ADR Status Definitions, Acceptance Evidence Standard, Change Protocol, Classification table, Merge Conditions; the generated header block is not hand-edited)
- `tools/check_adr_structure.py`
- `tools/check_adr_preservation.py`
- `tools/generate_adr_authority.py` (run only, to regenerate the mirror)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `docs/00_governance/governance_04_documentation-checks.md`- `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`
- `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_00_document-guide.md`
- `adr-template.md` (repository root)
- `tools/check_docs_quality.py`
- `rules/tool-gates.md`
- `config/adr_authority.toml` (confirm no change is needed)
- `tests/tools/` (new and updated tests for the checkers)

## Required Changes
- Replace the "always retain" exception for Alternatives Considered, Approval Record and Withdrawn ADRs with the current-state retention rule (D1, D4, D5).
- Redefine the Acceptance Evidence Standard around the minimal in-ADR record and the ledger cross-reference; forbid inferred approval; state the grandfathering rule (D1, D2).
- Keep the pending amendment form and the `Current Decision Approval (pending)` to `AAL-NNN` correspondence unchanged.
- Update the Classification table: Retain, Rewrite, Remove and Needs confirmation rows follow the new rule.
- Add the missing-evidence merge blocker to Merge Conditions.
- Make Alternatives Considered optional in the structure checker, keep the approval-state and AAL checks, and add a check of the approval record format.
- Add the opt-in history-cleanup marker to the preservation checker (D3) with the protections listed above.
- Regenerate the header-list mirror with the generator; confirm `--check` shows no diff.
- Synchronize the dependent documents and `rules/tool-gates.md` rows.
- Add regression tests (see Testing Expectations).

## Constraints
- Master only; no new branch. One commit keeps documents, checkers, generated block and tests consistent.
- Generated blocks are never edited by hand.
- Documents under `docs/` are written in English and follow `skills/DESIGN.md` content policy.
- No approval record or evidence may be fabricated; missing evidence is `Needs confirmation`.
- Pending (unapproved) decisions must never be treated as implementable.

## Acceptance Criteria
- An Accepted ADR without an Alternatives Considered section passes `check_adr_structure.py`, and one with it still passes.
- A change to Decision, invariants or `## Approval` without the cleanup marker still produces ERROR in `check_adr_preservation.py`; with the marker, only the permitted history sections may be removed.
- A malformed or missing approval record is reported by the structure checker.
- The pending-amendment and `AAL-NNN` correspondence check is unchanged and still passes.
- A Withdrawn ADR does not appear in the authority graph.
- `generate_adr_authority.py --check` reports no diff and `governance_01` matches the checker constants.
- Every document listed under Target Files that cites the old rule is updated; no stale statement of the old always-retain rule remains.
- All existing ADRs still pass all ADR checkers without edits.

## Testing Expectations
- New and updated tests under `tests/tools/` for `check_adr_structure.py` and `check_adr_preservation.py` covering the cases in Acceptance Criteria.
- `uv run python tools/generate_adr_authority.py --check`.
- `uv run python tools/check_adr_structure.py`, `check_adr_preservation.py`, `check_adr_invariant_matrix.py`, `check_adr_reference.py`, `check_adr_authority.py`.
- `uv run python tools/check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_docs_consistency.py`.
- `uv run python tools/run_validation_gates.py` as the final gate.

## Documentation Impact
Documentation must be updated: governance policy and checks documents, the ADR Index and guide, and the ADR template. Record intent, boundaries, constraints and failure behavior of the new retention rule and the approval record. Mark untraceable existing task-level approvals as Needs confirmation. Do not add file trees, symbol tables or implementation-location statements.

## Out of Scope
- Rewriting or shortening existing ADR bodies.
- Deleting Withdrawn ADR files or resolving the 10 references to ADR-010 (separate follow-up issue).
- Approving any pending ADR amendment.
- Changing application code behavior.
- Introducing a pull-request review process.

## Dependencies
- N/A: none. No open issue or plan under `issues/` or `plans/` touches these files (checked 2026-12-07). The follow-up issue for Withdrawn ADR deletion depends on this one and is not yet filed.

## Unresolved Questions
- 不明: whether `config/adr_authority.toml` needs any change; expected none.
- 不明: which of the 17 task-level approvals can be traced to an original instruction; the inventory is a plan-time task.
- 不明: the exact form of the history-cleanup marker (D3 fixes the principle, not the syntax); to be proposed in the plan.

## AI Implementation Instruction
- Edit only the files listed under Target Files; keep each change minimal.
- Change the checkers before the documents, regenerate the mirror with the generator, and never hand-edit the generated block.
- Do not edit existing ADR bodies, do not approve pending items, and do not create approval evidence.
- Preserve the pending amendment rules and the AAL correspondence.
- Stop and report any open question instead of deciding it.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-122928
- **Related target files**: `docs/00_governance/governance_01_documentation-policy.md`, `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/generate_adr_authority.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_00_document-guide.md`, `adr-template.md`, `tools/check_docs_quality.py`, `rules/tool-gates.md`, `config/adr_authority.toml`, `tests/tools/`
