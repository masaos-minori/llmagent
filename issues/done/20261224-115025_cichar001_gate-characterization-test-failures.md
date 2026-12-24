# Decide whether a failing characterization test may pass CI

## Priority
Medium

## Summary
CI ignores the pytest exit code, and the deciding step only reports characterization failures.

## Background
- `.github/workflows/ci.yml` runs pytest with `continue-on-error: true`.
- `tools/check_test_taxonomy.py --junit-xml` fails on contract and unclassified failures; characterization failures are report-only, as `rules/toolchain.md` documents.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed the CI behavior.
- Refuted the recommendation to block: `rules/toolchain.md` records the report-only policy as a governance approval of 2026-11-27, so rule and CI already agree and blocking would reverse an approval.
- An empty, missing, or unreadable JUnit file makes the report step exit 2, so a crashed run does not pass.

## Problem
A functional regression covered only by a characterization test reaches the main branch with a green run.

## Reason for Change
The policy is approved and documented; the gap is that a failure is easy to miss.

## Implementation Intent
Keep the approved policy unless the owner amends it, and make failures visible.

## Target Files or Areas
- `.github/workflows/ci.yml`
- `tools/check_test_taxonomy.py`
- `rules/toolchain.md`

## Required Changes
- Record the decision and, if it changes, update the gate.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The rule and the CI behavior agree.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the documents that state the changed behavior.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Block (recommended) or keep report-only with a stated reason.

Decision (2026-12-24): Keep report-only (changed from the Issue's recommendation) and make failures visible. Blocking needs the owner to amend the 2026-11-27 approval.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115025
- **Related target files**: `.github/workflows/ci.yml`, `tools/check_test_taxonomy.py`, `rules/toolchain.md`
