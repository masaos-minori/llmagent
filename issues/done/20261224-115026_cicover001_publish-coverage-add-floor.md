# Publish CI reports and set a total coverage floor

## Priority
Medium

## Summary
Total coverage is neither gated nor kept.

## Background
- `[tool.coverage.report]` has no `fail_under`; CI gates changed lines only.
- `ci.yml` uploads neither `coverage.xml` nor `report.xml`.
- `ci.yml` runs its ruff and bandit steps on `scripts/` only.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: no floor and no upload.
- Refuted: `tests/` and `tools/` are not skipped by ruff, since CI runs all pre-commit hooks on all files.
- A `fail_under` in `pyproject.toml`, as the Issue proposes, would break partial local coverage runs.

## Problem
Total coverage cannot be read after a run and can fall unnoticed.

## Reason for Change
There is no record to investigate from and no floor.

## Implementation Intent
Upload both reports, then set a floor from the measured value.

## Target Files or Areas
- `.github/workflows/ci.yml`
- `pyproject.toml`

## Required Changes
- Upload the two reports as artifacts.
- Measure total coverage and set `fail_under` at or just below it.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A CI run keeps both reports.
- A drop below the floor fails the run.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
`rules/toolchain.md`, if the CI steps it lists change.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
The floor value and whether ruff and bandit cover more directories.

Decision (2026-12-24): Floor 95, on the CI command line.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115026
- **Related target files**: `.github/workflows/ci.yml`, `pyproject.toml`
