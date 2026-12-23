# Align the suppression-grandfather policy with the whole-repo hook scope

## Priority
High

## Summary
`tools/check_suppression_justification.py` documents that violations are
grandfathered so only new or modified ones fail, but its pre-commit hook runs the
whole-repo scan, so a legacy violation in an unmodified file blocked commit
creation. Bring the documented policy and the execution scope into alignment:
register legacy violations in the tool's grandfather list, or scope the hook to
changed files.

## Background
Operationally observed on 20261223: `uv run pre-commit run --all-files` failed on
`tests/mcp_servers/test_input_schema_source.py` line 230, an unjustified
`type: ignore` that predates the commit batch (present at `HEAD` before the batch,
confirmed via `git show HEAD`). The tool's docstring states the grandfather design
("grandfathered so only new/modified violations fail the check"), and the file was
not in its grandfather list. The `.pre-commit-config.yaml` hook runs with
`pass_filenames: false`, so any commit touching a Python file runs the whole-repo
scan. The line was fixed (justification comment added) inside the batch commit as
an unrelated change, which required a mixed-concern report to the user.

## Problem
A tool documented as failing only new or modified violations fails on legacy debt,
blocking commits unrelated to that debt and forcing unrelated fixes into
work-item commits — which breaks commit-scope hygiene.

## Reason for Change
Any commit touching any Python file can be blocked by legacy suppression debt it
did not create. The cost was already paid in this session, and the mismatch stays
live for every future commit.

## Implementation Intent
Choose one mechanism at planning. Recommended: make the tool's grandfather list the
authoritative source and register the existing violations found in the session, so
the documented policy matches what the whole-repo scan enforces. Alternative: scope
the hook to changed files, which requires changing the hook's `pass_filenames:
false` execution design. Do not batch-fix suppression comments beyond the mechanism
decision itself.

## Target Files or Areas
- `tools/check_suppression_justification.py` (grandfather list, option A)
- `.pre-commit-config.yaml` (hook scope, option B)
- `rules/coding.md` Suppression governance (note only if the mechanism changes)

## Required Changes
- One mechanism documented and implemented: grandfather-list registration or
  changed-file hook scope.
- The pre-existing violation that blocked this session is accounted for by the
  chosen mechanism or remains fixed as already landed.

## Constraints
- The justification format rules are not changed.
- No bulk rewriting of existing suppression comments.
- The hook stays a whole-repo scan only if option A is chosen; no hybrid scope.

## Acceptance Criteria
- A commit that touches no file with a registered violation passes the hook while
  legacy violations remain elsewhere.
- The chosen mechanism is stated in the tool docstring or the hook configuration.
- One unit test pins the behavior of the chosen mechanism.

## Testing Expectations
- Unit tests in `tests/tools/` for the grandfather/allowlist behavior (option A)
  or hook-scope behavior (option B).
- One verification run of the hook on a commit that touches only unrelated Python
  files, showing Pass with legacy violations present.

## Documentation Impact
`rules/coding.md` Suppression governance gains a note only if the enforcement
mechanism changes; no `docs/*.md` domain doc change is required.

## Out of Scope
- Fixing other legacy suppression violations beyond the mechanism decision.
- Changing the em-dash/`--` justification format rules.
- Reverting the already-landed fix of the line 230 violation.

## Dependencies
- No open issue covers this problem; the Phase 4 sibling check found no overlap.

## Unresolved Questions
- Which mechanism is authoritative (grandfather list vs changed-file hook scope) —
  `Needs confirmation`, recommended grandfather list, because the policy already
  intends grandfathering and the hook's whole-repo design assumes it.

## AI Implementation Instruction
Decide the mechanism before editing; implement exactly one. Keep the tool's
finding vocabulary and exit behavior unchanged. Add one test per mechanism case.
Do not fix unrelated suppressions.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-093241
- **Related target files**: tools/check_suppression_justification.py, .pre-commit-config.yaml, rules/coding.md
