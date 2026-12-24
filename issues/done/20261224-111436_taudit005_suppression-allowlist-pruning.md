# Whether to prune the remaining suppression-allowlist entries by adding justifications

## Priority
Low

## Summary
Decide whether the 40 entries left in `tools/check_suppression_justification.py`'s allowlist are
pruned by recording justifications at the suppression sites, or kept as they are.

## Background
`tools/check_suppression_justification.py` reports `# noqa`, `# type: ignore`, `# nosec`, and
similar suppressions that carry no justification, with an allowlist that exempts files or lines the
maintainer accepted (`DEFAULT_ALLOWLIST`, line 42; `--allowlist PATH` at line 141 overrides it with a
file of one path per line). During the test-suite audit the allowlist was pruned from 59 entries to 40:
two entries pointed at files that no longer exist and 17 covered zero unjustified suppressions. At
HEAD `1ccb5881b` the list holds 40 entries, every entry names a file that still exists
(`ls` over the parsed `DEFAULT_ALLOWLIST` reports none missing), and the exemptions hide 309
suppressations: the tool reports "All checks passed" with the default allowlist and
"309 issue(s) found" with an empty one (`uv run python tools/check_suppression_justification.py
--allowlist <empty file>`). Re-measured at HEAD `405b99a96` (2026-12-24): 40 entries, all naming
existing files, hiding 307 unjustified suppressions across 39 files; the entry
`tests/agent/shared/test_mcp_health_interpretation.py` now covers zero suppressions.

## Problem
Every allowlist entry is an accepted unjustified suppression with no recorded reason. A suppression
that is exempted cannot be reviewed later, and pruning the list is the only mechanism that turns an
accepted exemption into a documented decision. Whether the remaining 40 are worth converting into
justifications — and which of the 309 suppressions they hide — is a maintainer judgment, not a
mechanical cleanup.

## Reason for Change
The repository's lint and type gates read the allowlist, so its size directly bounds how much
unexplained suppression the gates tolerate.

## Implementation Intent
Two decisions in order: first, whether to reduce the list at all; second, for the entries kept,
record at each suppression site the one-line reason the entry was accepted, so the entry can be
deleted without the gate failing. Only entries whose suppressions turn out to be removable by
fixing the underlying issue should lead to a code change.

## Target Files or Areas
- `tools/check_suppression_justification.py` (`DEFAULT_ALLOWLIST`)
- The source files the 40 entries point at
- `tests/tools/test_check_suppression_justification.py`

## Required Changes
- Produce the current entry-to-suppression mapping from the tool's own output.
- For each entry, record the decision: keep, justify in place, or remove the suppression.
- Delete an allowlist entry only after its suppressions either carry justifications or are gone.
- Keep the tool's own tests covering the allowlist's behavior.

## Constraints
- Do not add a justification comment to satisfy the gate without a real reason; a justification is a
  claim the reviewer has to be able to check.
- Removing a suppression may expose a real lint, type, or security finding; that work belongs in a
  separate issue if it changes behavior.
- The tool is a validation gate: its behavior change must stay compatible with
  `tools/run_validation_gates.py`.

## Acceptance Criteria
- Each of the 40 entries has a recorded decision.
- `uv run python tools/check_suppression_justification.py` still reports "All checks passed", and
  the number of covered suppressions is recorded before and after.
- `uv run pytest tests/tools/test_check_suppression_justification.py -q` passes.
- If entries are pruned, the allowlist length is smaller and no unjustified suppression is reported.

## Testing Expectations
- Unit: the tool's existing tests, plus a test for any allowlist-shape change.
- Gate: `uv run python tools/check_suppression_justification.py` and
  `uv run python tools/run_validation_gates.py --full` for any `scripts/` change.
- Static: `uv run ruff check scripts/`, `uv run mypy scripts/` if suppressions are removed.

## Documentation Impact
If the maintainer records a rule for when an allowlist entry is acceptable, record it where the
repository's suppression rules already live rather than in a new document. No `docs/*.md` change is
required by `docs/00_index.md`'s task-scope mapping for a tools-only change.

## Out of Scope
- Removing a suppression whose fix changes runtime behavior.
- Changing the tool's detection rules or severity policy.
- Re-litigating the 19 entries already pruned.

## Dependencies
None.

## Unresolved Questions
- Does the maintainer want the allowlist reduced at all, or is 40 the accepted steady state?
- Which of the 40 entries hide suppressions that a real fix would remove, as opposed to suppressions
  that exist because the tool's rule is wrong for that site?

## AI Implementation Instruction
Drive the work from the tool's own output rather than a hand-built list. Add a justification only
with the reason the gate checks for, and never batch-remove suppressions across files in one step.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111436
- **Related target files**: `tools/check_suppression_justification.py`, `tests/tools/test_check_suppression_justification.py`
