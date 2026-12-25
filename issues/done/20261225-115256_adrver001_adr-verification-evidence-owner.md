# Decide where ADR verification evidence is owned before consolidating test lists

## Priority
Medium

## Summary
The owner's ADR work prompt (work 05) asks to replace the detailed test lists inside ADRs with references to the ADR Invariant Verification Matrix. The repository currently defines the ADR body as the canonical evidence record and the matrix as its mirror. Decide which side owns the evidence, then align the checkers and documents with that decision before any test list is moved.

## Background
During the ADR compression pilot (ADR-008, ADR-013, ADR-020; commits `47b603145`, `698e741e6`, `d78e32de1`, `26b0e1d65`), the owner's prompt `memo-issue.md` (ignored by git through `.gitignore:2`, so not a repository artifact) listed work 05: when the matrix holds the needed information, turn the ADR's detailed test list into a reference. That work was not performed because of the conflict below. Evidence (Explicit in code):

- `tools/check_adr_invariant_matrix.py` line 26 states that the ADR body Verification section is the canonical evidence record and that the index mirrors it. Rule 3 requires every test file cited by an ADR body for an invariant to be contained in the matrix rows of that invariant; rule 4 reports an invariant whose matrix row cites tests while the ADR body records no test evidence for it.
- `docs/10_adr/adr_01_index.md` line 185 repeats the rule: a mismatch is resolved by correcting the matrix to the ADR body.
- `tools/check_adr_preservation.py` reports ERROR when a backtick-quoted `path.py::test` citation is added or removed in an ADR, and when `## Approval` or `## Known Deviations` text changes.
- The pilot measured only 1.3% for ADR-008 (46343 to 45734 bytes) because Verification, Approval, Invariants, and test citations are protected. Verification is 19% of ADR-008 (8775 of 46343 bytes before the pilot).

## Problem
The prompt and the repository rules point opposite ways: the prompt treats the matrix as the evidence owner, while the checkers, the matrix document, and the ADR body treat the ADR body as the owner. Moving test lists without a decision would either fail `check_adr_invariant_matrix` and `check_adr_preservation`, or lose evidence traceability. Unresolved, it also keeps the 30-40% size target unreachable.

## Reason for Change
Not time-sensitive. A decision is needed before the compression work continues, because Verification is the largest protected block and the only place where a meaningful size reduction could come from.

## Implementation Intent
Decide the evidence owner first; implement only what the decision requires.

- Option 1 (keep): the ADR body stays the owner. Record that work 05 does not apply and close the question. No checker or ADR change.
- Option 2 (matrix owns): the matrix becomes the owner. This reverses rules 3 and 4 of `check_adr_invariant_matrix`, the `adr_01_index.md` statement, and the test-citation rule of `check_adr_preservation`, and needs a migration order that never leaves an invariant without evidence.
- Option 3 (split): the ADR body keeps one summary row per invariant (verification method, state, blocking class, a reference), and the per-test detail lives in the matrix. The checker rules are then redefined for that split.

The recommendation is Option 1 unless the owner accepts the checker and governance change of Option 2 or 3, because the size gain is the only benefit and the cost is weaker per-ADR self-containment of evidence.

## Target Files or Areas
- `tools/check_adr_invariant_matrix.py` and `tools/check_adr_preservation.py` (only for Option 2 or 3)
- `docs/10_adr/adr_01_index.md` (the matrix and its ownership statement; only for Option 2 or 3)
- `docs/00_governance/governance_01_documentation-policy.md` (ADR Change Protocol; only for Option 2 or 3)
- `docs/10_adr/adr_02_*.md` Verification sections (only after an approved Option 2 or 3)

## Required Changes
- Record the owner's choice among Option 1, 2, and 3.
- Option 1: record that work 05 is not applied, in the issue or plan hand-off, and stop.
- Option 2 or 3: define the target evidence structure, the checker rule changes, and the migration order in a Plan, and obtain governance approval before editing any checker.

## Constraints
- Do not change an invariant's verification state, Blocking class, or evidence while moving or referencing it (`Partial` stays `Partial`, `Not verified` stays `Not verified`).
- No approval text, Known Deviations, Decision, or invariant wording changes.
- Pending amendments and the ADR Approval Ledger are not touched.

## Acceptance Criteria
- The decision (Option 1, 2, or 3) is recorded by the owner.
- For Option 1: no repository change is required and the question is closed.
- For Option 2 or 3: `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py` pass after the change, with every invariant's evidence traceable from the ADR to the matrix.

## Testing Expectations
- Option 1: Not required (no change).
- Option 2 or 3: unit tests for the changed checker rules under `tests/tools/` (the existing tests of `check_adr_invariant_matrix` and `check_adr_preservation` are updated), plus the documentation checkers listed in Acceptance Criteria.

## Documentation Impact
Option 1: none. Option 2 or 3: update the matrix ownership statement in `docs/10_adr/adr_01_index.md`, the ADR Change Protocol in `docs/00_governance/governance_01_documentation-policy.md`, and the checker descriptions in `tools/TOOL_DESCRIPTIONS.md`.

## Out of Scope
- Moving implementation details out of ADRs (done in the pilot where a design document already owned them).
- Changing any invariant, decision, or approval record.
- The 30-40% size target itself and the owner's prompt file.
- Editing the checkers before the decision is recorded.

## Dependencies
N/A: none. The sibling check (`uv run python tools/view_workitem.py list --dir all --since 20261101 --grep "check_adr_invariant_matrix|Verification Matrix|evidence record"`) found only archived implementation procedures that use or list the checker; the archived issue `issues/done/20261225-110911_adrcmp001_revise-adr-compression-target.md` and its Plan record the pilot and do not overlap.

## Unresolved Questions
Resolved (20261225, issue-to-plan Step 2): Option 1 was adopted. The owner was shown the default (Option 1, ADR body stays the canonical evidence record) and instructed to start; no objection was raised. Work 05 of the owner prompt is not applied.

- Evidence (Explicit in code): `tools/check_adr_invariant_matrix.py` line 26 and `docs/10_adr/adr_01_index.md` line 185 already state that the ADR body Verification section is the canonical record and the matrix mirrors it; `tools/check_adr_preservation.py` keeps `path.py::test` citations as ERROR (`_TEST_REF_RE`, line 87; `_ERROR_SECTIONS`, line 106).
- Acceptance Criteria for Option 1 hold without a repository change, so no Plan or implementation is created.
- 不明 (open, not blocking): whether the remaining literal duplication (about 0.3% of all ADR bytes, an estimate from the pilot) should still be reduced. Option 2 or 3 can be reopened as a new issue if the owner accepts the checker and governance change.

## AI Implementation Instruction
Do not edit any checker, ADR Verification section, or matrix row until the owner's choice is recorded. For Option 2 or 3, produce a Plan first, change one rule or one ADR per step, keep each step revertable, and stop on any `Not verified` or `Partial` state change.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-115256
- **Related target files**: `tools/check_adr_invariant_matrix.py`, `tools/check_adr_preservation.py`, `docs/10_adr/adr_01_index.md`, `docs/00_governance/governance_01_documentation-policy.md`
