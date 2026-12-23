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

Verification (2026-12-23, adversarial pass):
- `uv run python -m tools.check_suppression_justification` passes on the current master, so there is
  no existing violation to register. The violation that blocked commits was the newly added
  `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:395` (commit `b5173a9d1`), fixed in
  `f893280fc`; the `test_input_schema_source.py` line of this issue is also clean now.
- `DEFAULT_ALLOWLIST` is file-level; its own comment says an entry "hides regressions in that path",
  so it cannot implement "only new or modified violations fail". The docstring claim is inaccurate.
- The hook has `pass_filenames: false` and `types: [python]`; the gate `check_suppression_justification`
  in `tools/_validation_gate_defs.py` also scans the whole repository and passes no files.
- The tool accepts `files` but resolves them against `ROOT_DIR` only when printing
  (`filepath.relative_to(ROOT_DIR)` fails for a relative path) and matches the allowlist by absolute
  path, so passing the hook's relative file names needs path resolution in the tool.

## Problem
A tool documented as failing only new or modified violations fails on legacy debt,
blocking commits unrelated to that debt and forcing unrelated fixes into
work-item commits — which breaks commit-scope hygiene.

## Reason for Change
Any commit touching any Python file can be blocked by legacy suppression debt it
did not create. The cost was already paid in this session, and the mismatch stays
live for every future commit.

## Implementation Intent
Decided 2026-12-23 (user): option B, scope the hook to the changed files. The hook passes the files of
the commit (`pass_filenames: true`, limited to `scripts/` and `tests/` Python files); the tool
resolves given paths against `ROOT_DIR`. CI keeps `pre-commit run --all-files`, so the whole
repository is still scanned there. The allowlist is not changed; the misleading grandfather comment
is corrected.

## Target Files or Areas
- `.pre-commit-config.yaml` (hook `check-suppression-justification`)
- `tools/check_suppression_justification.py` (path resolution, comment)
- `tests/tools/test_check_suppression_justification.py`
- `rules/coding.md` Suppression governance (note on the enforcement scope)

## Required Changes
- The hook runs on the commit's changed `scripts/` and `tests/` Python files only.
- The tool accepts relative file arguments (resolved against the repository root) and keeps its
  default whole-repository scan with no arguments.
- The header comment of `DEFAULT_ALLOWLIST` states what the allowlist does (file-level skip).
- `rules/coding.md` states the hook scope (changed files) and the CI scope (all files).

## Constraints
- The justification format rules, the finding vocabulary, and the exit behavior are unchanged.
- No bulk rewriting of existing suppression comments; the gate definition in
  `tools/_validation_gate_defs.py` is not changed (hook-versus-gate parity is checked in planning).
- No hybrid scope: the hook scans only the commit's files.

## Acceptance Criteria
- A commit touching no file that holds an unjustified suppression passes the hook while such a file
  exists elsewhere.
- A relative path argument is scanned and reported (no `ValueError`).
- The mechanism is stated in the hook configuration comment and the tool.
- One unit test pins the file-argument behavior.

## Testing Expectations
- Unit tests in `tests/tools/` for the grandfather/allowlist behavior (option A)
  or hook-scope behavior (option B).
- One verification run of the hook on a commit that touches only unrelated Python
  files, showing Pass with legacy violations present.

## Documentation Impact
`rules/coding.md` Suppression governance gains a note only if the enforcement
mechanism changes; no `docs/*.md` domain doc change is required.

## Out of Scope
- Fixing other suppression violations; changing the em-dash justification rules.
- Changing the gate definition or the CI `--all-files` run.

## Dependencies
- No open issue covers this problem; the Phase 4 sibling check found no overlap.

## Unresolved Questions
N/A: option B (changed-file hook scope) was selected on 2026-12-23; option A has nothing to register and is withdrawn.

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
