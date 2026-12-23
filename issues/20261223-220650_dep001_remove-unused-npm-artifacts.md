# Remove unused npm manifest files from the repository root

## Priority
Low

## Summary
Remove the tracked `package.json` and `package-lock.json` (whose only dependency is
`@ai-sdk/openai-compatible`) because no build, CI job, script, tool, or document in this
repository consumes them, leaving the repository Python-only.

## Background
- The files were added by commit `f54755d56` (2026-07-11, "ci: add GitHub Actions
  workflow, tox config, and npm dependencies") together with the initial GitHub Actions
  setup; `git log --oneline --follow -- package.json` shows exactly this one commit.
- No consumer exists anywhere in the repository:
  - `rg -i "node|npm" .github/workflows/ci.yml` returns no matches.
  - `rg -l "package.json" scripts/ tools/ deploy/ .github/` returns no matches.
  - `rg -l "ai-sdk" docs/ scripts/ tools/` returns no matches.
  - The single `deploy/build_binaries.sh` hit from a case-insensitive search is the
    substring "node " inside a Japanese comment about inodes (false positive).
- The local `node_modules/` tree is untracked and gitignored (`.gitignore` line 231,
  `rg -n "node_modules" .gitignore`).
- The only in-repo mention of `package-lock.json` outside the files themselves is an
  archived historical plan (`plans/done/20260629-094141_plan.md`).

## Problem
Two tracked npm manifest files with zero consumers. They mislead readers into thinking
the repository contains a JavaScript component and add noise to every dependency and
hygiene review.

## Reason for Change
No time-critical trigger; this is pure hygiene. The removal is safe, self-contained,
and fits the current workflow-improvement cleanup wave (the wfimp001-014 plans active
as of 2026-12-23).

## Implementation Intent
Delete the two manifest files from version control and drop the now-orphaned
`node_modules/` entry from `.gitignore`. No code or configuration change. Before the
deletion, the implementer confirms no consumer exists outside the repository (see
Unresolved Questions); the deletion itself is a git-only operation. The generic
`node_modules` exclusions in `tools/check_module_size.py` (SKIP_DIRS) and
`tools/detect_stale_references.py` (excluded directory names) are directory-name
filters, remain valid after the deletion, and stay untouched.

## Target Files or Areas
- `package.json`
- `package-lock.json`
- `.gitignore` (the `node_modules/` entry)

## Required Changes
- Remove `package.json` and `package-lock.json` from version control.
- Remove the orphaned `node_modules/` line from `.gitignore`.
- Delete the local `node_modules/` directory (untracked local artifact only).

## Constraints
- Python dependency management is untouched: `pyproject.toml` and `uv.lock` must not change.
- CI stays green: no CI step references npm (verified above), so no workflow edit is needed.
- Archived documents under `issues/done/` and `plans/done/` that mention these files are
  historical records and must not be edited.

## Acceptance Criteria
- `package.json` and `package-lock.json` are absent from the working tree and from
  `git ls-files`.
- No tracked source references them: `rg -l "package\.json|ai-sdk" scripts/ tools/ deploy/ .github/ docs/ init.d/ conf.d/` returns nothing.
- `.gitignore` no longer contains a `node_modules/` entry.
- `pyproject.toml` and `uv.lock` are unchanged (`git diff -- pyproject.toml uv.lock` is empty).
- Validation gates pass: `uv run python tools/run_validation_gates.py`.

## Testing Expectations
No behavior change. Run the repository validation gates; no test changes are expected.

## Documentation Impact
None — no `docs/*.md` references these files (`rg -l "ai-sdk" docs/` returns nothing).

## Out of Scope
- Python dependency management or dependency version changes.
- The generic `node_modules` directory exclusions inside `tools/` (SKIP_DIRS and the
  stale-reference excluded-directory list).
- Editing archived historical plans or issues that mention `package-lock.json`.
- Adding or changing any CI workflow step.

## Dependencies
N/A: none (sibling check: no open issues exist; the active plans wfimp001-014 and
proctime001 are workflow-governance work with no file overlap; the recent done issue
`issues/done/20261210-094844_stale001_stale-refs-mutants-noise.md` targets stale-reference
checker noise from `mutants/`, a different concern).

## Unresolved Questions
- Was `@ai-sdk/openai-compatible` added for a planned JavaScript tooling feature that
  lives outside this repository? The introducing commit bundled it with the initial CI
  setup and left no usage trail in the repository. The owner should confirm no planned
  consumer exists before deletion; if one does, close this issue instead.

## AI Implementation Instruction
Keep the change minimal: remove the two manifest files from version control, delete the
single `node_modules/` line from `.gitignore`, and delete the local `node_modules/`
directory. Do not edit any other file, including archived documents. Do not regenerate
lock files. Run the validation gates. If any real consumer of these files is discovered
during the work, stop and report instead of deleting.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-220650
- **Related target files**: `package.json`, `package-lock.json`, `.gitignore`