# Align the stated and analysed Python version with the venvs

## Priority
Low

## Summary
`AGENTS.md` says the build runs 3.13, but the dev and production venvs run 3.14.

## Background
- `uv run python -V` prints 3.14.10.
- `requires-python` is `>=3.13`; ruff targets `py313`; mypy and pyright use 3.13.
- `AGENTS.md` states that `uv run` and builds use 3.13.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed the mismatch: dev and production venvs run 3.14.10 while CI and every tool target run 3.13.
- Refuted the earlier recommendation to move to 3.14: with ruff `target-version = py314`, 67 files are reformatted and `except (A, B):` becomes `except A, B:`, which 3.13 cannot parse, so `requires-python`, CI, and seven workflows would also have to move.

## Problem
Static analysis checks semantics that differ from the runtime, and the stated fact is wrong.

## Reason for Change
A version-specific problem can pass analysis.

## Implementation Intent
Choose the version and make the venvs, tool targets, and documents agree.

## Target Files or Areas
- `AGENTS.md`
- `pyproject.toml`
- `rules/env.md`

## Required Changes
- Record the chosen version and update the targets or the venvs.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The documents, tool targets, and `uv run python -V` agree.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
AGENTS.md and rules/env.md.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Move the targets to 3.14 or pin the venvs to 3.13.

Decision (2026-12-24): Pin the venvs to 3.13 (changed from the Issue's recommendation after measurement).

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115037
- **Related target files**: `AGENTS.md`, `pyproject.toml`, `rules/env.md`
