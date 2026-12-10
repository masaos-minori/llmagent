# Decide the status of the disabled Backward Compatibility Check workflow that docs describe as merge-blocking

## Priority
Medium

## Summary
`.github/workflows/backward-compat-check.yml` has been disabled manually in GitHub since 2026-07-02 and would also crash on a missing PyYAML install if enabled, while `docs/00_governance/governance_04_documentation-checks.md` states that a GV-017 finding "blocks the merge because `backward-compat-check.yml` fails on any finding" and that CI passes the check's opt-in flag. Make the repository state and the documentation agree: either repair and re-enable the workflow, or remove it and correct the documented enforcement.

## Background
- GitHub reports the workflow `Backward Compatibility Check` (id 304719278) as `disabled_manually`, last updated 2026-07-02, with its last runs on 2026-07-01 (`success`) (Operationally observed, `gh workflow list --all` and `gh api repos/{owner}/{repo}/actions/workflows/304719278`). Who disabled it and why is not recorded in the repository.
- The workflow file was edited after that date: `3bd80b514` (2026-10-23, "make the compat doc-symbol check blocking in CI and pre-commit") and `d0da368a7` (2026-11-15, leftover-phrase checker wired into CI) changed it, so the edits never ran (git history, Operationally observed).
- The documentation relies on it: `docs/00_governance/governance_04_documentation-checks.md:291` says a GV-017 finding blocks the merge because `backward-compat-check.yml` fails on any finding, and the GV-017 row (line 329) lists the enforcement as `PR`, `Blocking`, "Opt-in flag, which CI passes" (Explicit in docs).
- No other workflow runs the check: `.github/workflows/ci.yml` has no reference to `check_compat_shims`; the remaining enforcement is the pre-commit hook `check-compat-shims` (`.pre-commit-config.yaml:36-41`) and the manual command of `rules/tool-gates.md:40` (Explicit in code).
- If enabled as it stands, the job would fail at its only step: it runs bare `python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` after `actions/setup-python@v5` with no install, and the checker imports `tools/_docs_markdown.py`, which imports `yaml`. Reproduced in an isolated Python 3.13 environment without PyYAML: `ModuleNotFoundError: No module named 'yaml'`, exit 1 (Operationally observed). The same defect class is planned for the nine docs workflows in `plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md`, which excludes this workflow.
- The checker passes on the current content: `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` exits 0 (`All checks passed`) at HEAD (Operationally observed).

## Problem
The documented merge-blocking guarantee for removed-name reintroduction does not exist in CI. Only a local pre-commit hook enforces it, which a contributor can skip or never install, and the documentation tells a reader the opposite.

## Reason for Change
The mismatch affects what reviewers assume a green pull request proves. The checker currently passes, so nothing is failing; the exposure is that a regression would go unnoticed in CI. Timing is not urgent, and the priority reflects a documentation and enforcement mismatch that can lead to a wrong assumption.

## Implementation Intent
Make one decision about the workflow and apply it consistently to the file, the GitHub state, and the documentation.

- Repair path: add the dependency install before the checker step in the same style as the planned docs workflow fix, re-enable the workflow in GitHub, and confirm a run on a triggering push.
- Removal path: delete the workflow file and correct the documented enforcement (`governance_04` lines 291 and 329) to name the actual gates, namely the pre-commit hook and the validation gates.

Re-enabling a workflow in GitHub is an action on shared infrastructure and needs the owner's confirmation; the implementer MUST NOT do it unasked.

## Target Files or Areas
- `.github/workflows/backward-compat-check.yml`
- `docs/00_governance/governance_04_documentation-checks.md`

## Required Changes
- Ask the owner whether the manual disablement of 2026-07-02 was intentional and which path to take.
- Repair path: add one install step naming `pyyaml>=6.0` after `Set up Python` and before the checker step, keep `set -euo pipefail`, then re-enable the workflow only with the owner's confirmation, and confirm the conclusion of a triggering run.
- Removal path: remove the workflow file and rewrite the two documented statements to the real enforcement points.
- In either path, re-read the lines of `governance_04` that describe the check and make each statement true.

## Constraints
- No checker behavior, exit code, or exception manifest changes.
- Do not add `continue-on-error`, `--exit-zero`, or `if: always()`.
- Enabling or disabling a GitHub workflow is shared-infrastructure state: only with the owner's explicit confirmation.
- `docs/` text is English and follows `skills/DESIGN.md` Docs content policy.

## Acceptance Criteria
- The workflow file, the GitHub workflow state, and `governance_04_documentation-checks.md` describe the same enforcement.
- Repair path: a run of the workflow on a triggering push concludes `success` with no `ModuleNotFoundError`.
- Removal path: no document names `backward-compat-check.yml` as an enforcement point, and the documentation names the actual gates.
- `uv run python tools/check_auto_check_inventory.py` and the docs gates pass for the changed documentation.

## Testing Expectations
- Isolated pre-flight on the repair path: `uv run --isolated --no-project --python 3.13 --with "pyyaml>=6.0" python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` exits 0.
- `gh workflow list --all` and `gh run list --workflow backward-compat-check.yml` before and after.
- `uv run python tools/run_validation_gates.py --full` after the documentation change.

## Documentation Impact
`docs/00_governance/governance_04_documentation-checks.md` states where the removed-name check is enforced (CI workflow, pre-commit hook, validation gates), as boundaries and enforcement points only.

## Out of Scope
- The nine docs workflows and their install step (`plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md`).
- Changing what `check_compat_shims.py` checks or its exception manifest.
- The content failures of the governance workflow (`issues/20261210-094739_ci004_governance-docs-content-failures.md`).
- Removal of any compatibility code found by the check (the check reports none today).

## Dependencies
- Coordinated with `plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md` (sequencing, not blocking): on the repair path reuse its install-step wording so the ten workflows stay consistent.
- Re-verify the workflow state against GitHub before editing, because it is shared state that can change independently of the repository.

## Unresolved Questions
- Whether the manual disablement of 2026-07-02 was intentional, and why (`不明`; no record in the repository).
- Which path the owner prefers, repair or removal (`不明`).
- Whether the pre-commit hook plus the validation gates are accepted as sufficient enforcement of GV-017 (`不明`).

## AI Implementation Instruction
Do not enable or disable the GitHub workflow on your own; stop and ask for the owner's decision first. Keep the diff to the workflow file and the governance document. Do not change the checker or its manifest. Verify each documented enforcement statement against the repository before writing it, and report the commands run and their exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-094814
- **Related target files**: `.github/workflows/backward-compat-check.yml`, `docs/00_governance/governance_04_documentation-checks.md`
