# Prune stale entries from pyproject and the CI bandit call

## Priority
Low

## Summary
`pyproject.toml` names deleted files and a missing section.

## Background
- `[tool.mypy] exclude` and the coverage `omit` name `scripts/agent.py`; `omit` also names `scripts/db/store.py`. Neither file exists.
- CI runs `bandit -c pyproject.toml`, but there is no `[tool.bandit]` section.
- `[tool.setuptools.packages.find] include` lists no `audit_store*`, although `scripts/audit_store` is a package.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed all three.
- `audit_store` imports in production through `PYTHONPATH`, although the editable-install finder is built from the include list.

## Problem
Readers cannot tell which settings are in force.

## Reason for Change
The entries have no effect or look like omissions.

## Implementation Intent
Remove the dead entries and settle the two omissions.

## Target Files or Areas
- `pyproject.toml`
- `.github/workflows/ci.yml`

## Required Changes
- Delete the dead paths.
- Drop `-c pyproject.toml` or add the section.
- Add `audit_store*` to the package list, or record why it is left out.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Every path named in `pyproject.toml` exists.
- mypy, bandit, and coverage results are unchanged.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: tooling configuration only.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Whether `audit_store` is left out on purpose.

Decision (2026-12-24): Add `audit_store*`; no reason to leave it out was found.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115032
- **Related target files**: `pyproject.toml`, `.github/workflows/ci.yml`
