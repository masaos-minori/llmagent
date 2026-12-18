# Run the docs content policy gate with --strict locally to match CI

## Priority
Medium

## Summary
Make the local validation gate for `check_docs_content_policy.py` fail on the same findings as CI, so a docs policy warning is caught before the commit and not after the push.

## Background
- Explicit in code: the `check_docs_content_policy` gate in `tools/_validation_gate_defs.py` runs `tools/check_docs_content_policy.py` without `--strict`, so a warning exits 0 and the gate reports `Pass`. The CI workflow `.github/workflows/governance-docs-consistency.yml` runs the same tool with `--strict`, which exits 1 on any warning.
- Explicit in documentation: the row for this tool in `rules/tool-gates.md` states that `--strict` "is what CI runs, so a finding blocks the PR", yet the gate it maps to does not use it.
- Operationally observed: the pushes since 2026-12-16T21:35:43Z each turned the `Governance Docs Consistency` workflow red while the local gate for the same tool cannot fail on a warning (it runs without `--strict`); see issues/20261218-094121_govdocs001_fusion-stage-default-restatement.md for the single finding behind it.
- Strongly implied by code: `tests/tools/test_run_validation_gates.py` checks parity only against the `lint` job of `.github/workflows/ci.yml`, so a command that only a separate workflow runs has no parity check. `.pre-commit-config.yaml` has no hook for this tool.

## Problem
The local gate and CI disagree on what a docs policy warning means. A warning passes locally and fails in CI, so the failure is first seen on `master`, and nothing in the repository detects the disagreement.

## Reason for Change
The gap let 14 consecutive pushes land with a red workflow. Closing it only needs the gate to use the flag CI uses, but it can be done only after the current warning is fixed.

## Implementation Intent
Add `--strict` to the gate's command so its verdict equals CI's. Decide separately whether a parity test should cover the governance workflow; this issue records the question and does not widen the scope unless the owner agrees.

## Target Files or Areas
- `tools/_validation_gate_defs.py`
- `tests/tools/test_run_validation_gates.py`
- `rules/tool-gates.md`

## Required Changes
- Change the `check_docs_content_policy` gate command to `tools/check_docs_content_policy.py --strict`.
- Update or add a test in `tests/tools/test_run_validation_gates.py` that pins the gate command including `--strict`.
- Align the `rules/tool-gates.md` row for this tool with the gate (the row already says CI runs `--strict`; state that the gate does too).

## Constraints
- `--strict` exits 1 on any warning in `docs/`. At the time of writing exactly one warning exists (issues/20261218-094121_govdocs001_fusion-stage-default-restatement.md), so this change MUST land after that one.
- Fast mode must stay fast: the tool already runs in the gate today, only its exit rule changes.

## Acceptance Criteria
- With a docs default-value restatement staged, `uv run python tools/run_validation_gates.py` reports `Fail` for `check_docs_content_policy`.
- With no warning present, the gate reports `Pass`.
- `uv run pytest tests/tools/test_run_validation_gates.py -v` passes and covers the changed command.
- `uv run python tools/check_tool_descriptions_sync.py` passes.

## Testing Expectations
Unit test of the gate definition; a manual run of the gate against a temporary warning in a scratch copy of a document (not committed); `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`rules/tool-gates.md` row for `check_docs_content_policy.py`: state the strict gate behavior and keep the CI statement accurate.

## Out of Scope
- Fixing the current warning (tracked in issues/20261218-094121_govdocs001_fusion-stage-default-restatement.md).
- Changing the detector's rules, or adding a pre-commit hook.
- Extending the CI parity test to other workflows, unless the owner decides so (see Unresolved Questions).

## Dependencies
- Depends on: issues/20261218-094121_govdocs001_fusion-stage-default-restatement.md; the current warning must be fixed first, otherwise the strict gate fails every docs change.

## Unresolved Questions
- Needs confirmation: whether the parity test in `tests/tools/test_run_validation_gates.py` should also read `.github/workflows/governance-docs-consistency.yml`, so this class of drift is detected. Not decided here.
- Needs confirmation: whether other CI workflows run a tool with a stricter flag than its local gate. Only this tool was checked.

## AI Implementation Instruction
Change only the gate command, its test, and the one documentation row. Do not widen the parity test without the owner's decision. Stop and report if the strict gate fails on a warning other than the one in the sibling issue.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261218-094122
- **Related target files**: `tools/_validation_gate_defs.py`, `tests/tools/test_run_validation_gates.py`, `rules/tool-gates.md`
