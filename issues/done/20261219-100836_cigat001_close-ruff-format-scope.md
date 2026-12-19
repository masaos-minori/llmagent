# Close the ruff-format scope gap between the local fast gate and the CI pre-commit step

## Priority
Medium

## Summary
The local fast validation gate checks `ruff format` only on changed `scripts/` files, while the CI `Pre-commit` step checks every Python file in the repository through the `ruff-pre-commit` hook. Align the local gate's format-check scope with the CI scope so format failures are caught before push.

## Background
- `.github/workflows/ci.yml` lint job runs three format-related steps: `Lint check` (`uv run ruff check scripts/`), `Format check` (`uv run ruff format --check scripts/`, uv.lock ruff), and `Pre-commit` (`uv run pre-commit run --all-files`, with the `ruff-pre-commit` hook at rev `v0.15.14` covering all Python files in the repository).
- The local fast gate (`rules/toolchain.md` section 1, executed through `tools/run_validation_gates.py` per `rules/tool-gates.md`) runs ruff format only on changed `scripts/` files; it never scans the whole repository by design.
- The drift check (`run_validation_gates.py drift`, contract in `rules/tool-gates.md`) verifies the hook-to-gate correspondence (which hook maps to which gate); it does not compare their file scopes.

## Problem
Batch commits that touched `tests/` reached CI with an 89-character line in `tests/rag/ingestion/test_file_routing.py`. The local fast gate passed because the file was outside its format-check scope, and the CI `Format check` step passed because it covers `scripts/` only. The CI `Pre-commit` step failed with "1 file reformatted, 1462 files left unchanged" (run 50318127582, commit `6eeae40ce`), and a follow-up style commit `78aa54401` was needed. A probe against an 89-character line showed that both ruff 0.15.14 (hook rev) and ruff 0.15.16 (uv.lock default) demand a reformat at `line-length = 88`: the divergence is gate scope, not formatter-version behavior.

## Reason for Change
Red CI runs from format noise recurred in recent batch cycles and each one added a post-hoc style commit, weakening the CI signal used for governance and wasting a commit cycle per occurrence.

## Implementation Intent
Bring the local format check to the CI scope. Options to be evaluated in the Plan:
- Extend `run_validation_gates.py`'s format check to changed Python files under `tests/` and `tools/` in addition to `scripts/`.
- Add a batch-close step that runs `uv run pre-commit run --all-files` locally before a batch commit.
- Evaluate whether the `ruff-pre-commit` hook rev should track the `uv.lock` ruff version to prevent future formatter-version drift; record the policy even if not enforced.

## Target Files or Areas
- `tools/run_validation_gates.py`
- `rules/tool-gates.md` (gate scope wording and the drift contract row)
- `rules/toolchain.md` (fast-gate scope wording)
- `.pre-commit-config.yaml` (hook rev policy, only if the owner approves enforcement)

## Required Changes
- Extend the local fast gate's `ruff format --check` to changed Python files under `tests/` and `tools/`.
- Update the `rules/tool-gates.md` scope wording and the drift contract row for the format gate to match the new behavior.
- Add a test proving the fast gate fails on an over-long line in a changed `tests/` file.
- Record the hook-rev vs uv.lock version policy (track or pin) as a decision note in `rules/tool-gates.md`.

## Constraints
- The fast gate must stay fast: per-file checks on changed files only, never a whole-tree scan.
- Do not remove or weaken any CI workflow step; changes to `.github/workflows/ci.yml` require explicit owner approval.
- Do not reformat files unrelated to the change; current HEAD is format-clean under both ruff versions.

## Acceptance Criteria
- A changed `tests/` or `tools/` file containing a line that `ruff format` would rewrite makes the local fast gate fail.
- The local gate still passes cleanly on a format-clean HEAD and its runtime stays in the seconds range.
- `rules/tool-gates.md` gate-scope wording matches actual tool behavior and the `drift` check passes.
- The next batch push passes the CI `Pre-commit` step on the first attempt.

## Testing Expectations
- Unit test for `run_validation_gates.py` using a fixture repository containing a badly formatted non-`scripts/` Python file.
- Regression probe: the same fixture run through `ruff format --check` (hook-version ruff) and through the local gate must produce the same verdict.
- `run_validation_gates.py drift` contract check after the rule wording update.

## Documentation Impact
Update `rules/tool-gates.md` (gate scope, drift contract row) and `rules/toolchain.md` section 1 to state the corrected scope, and record the hook-rev policy decision.

## Out of Scope
- Unifying the two ruff versions in force in the repository (record a policy; enforce only with owner approval).
- Changes to CI workflow steps.
- Reformatting existing files.

## Dependencies
N/A: none

## Unresolved Questions
- Whether extending the changed-file scope is sufficient or a batch-close `pre-commit run --all-files` is also required.
- Whether the `ruff-pre-commit` hook rev should be bumped to track the `uv.lock` ruff version going forward.

## AI Implementation Instruction
Extend the gate scope minimally and keep changed-file-only checking; do not touch `.github/workflows/ci.yml` without explicit owner approval; update `rules/tool-gates.md` and the drift contract row in the same change as the tool behavior.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-100836
- **Related target files**: `tools/run_validation_gates.py`, `rules/tool-gates.md`, `rules/toolchain.md`, `.pre-commit-config.yaml`
