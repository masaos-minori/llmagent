# Replace the two argument-narrowing asserts in command handlers

## Priority
Low

## Summary
`_ContextMixin._cmd_history` and `_SessionMixin._session_list` use `assert` to narrow the `int | None` return of `utils.parse_int_arg`, even though both pass a non-`None` default so the value cannot be `None`. Bandit reports exactly two B101 items in the package; the repository's Pythonic safety constraints forbid `assert` in business logic.

## Background
`uv run bandit -r scripts/agent/commands -c pyproject.toml` reports exactly two B101 `assert_used` items (Low/High), one in each handler; `rg -n "^\s+assert " scripts/agent/commands/*.py` returns only those two. Both call `utils.parse_int_arg` with a non-`None` `default`, so the assert exists only to satisfy static narrowing against the declared `int | None` return type. The CI security gate runs bandit at `-ll` (Medium and above), so these never surface in the gate. `skills/DESIGN.md` "Pythonic safety constraints" requires explicit exceptions instead of `assert` in business logic. The same posture was rated Low in `issues/20261221-020100_flowrev004_model-invariant-assert.md`.

## Problem
The package keeps production asserts the repository rule forbids, and the `parse_int_arg` signature pushes a narrowing obligation onto every call site that supplies a default.

## Reason for Change
Repository rule compliance and removing a shape that manufactures needless assert call sites.

## Implementation Intent
Either replace the two asserts with an explicit `if value is None: write_validation_error(...); return`, or give `parse_int_arg` an overload/return shape guaranteeing non-`None` when a default is passed, so no narrowing is needed at any call site.

## Target Files or Areas
- `scripts/agent/commands/cmd_context.py` (`_cmd_history`)
- `scripts/agent/commands/cmd_session.py` (`_session_list`)
- `scripts/agent/commands/utils.py` (`parse_int_arg`, if the signature route is chosen)

## Required Changes
- `rg "^\s+assert " scripts/agent/commands/*.py` returns nothing.
- mypy stays clean with the chosen narrowing form.

## Constraints
- User-visible validation behavior unchanged (an invalid value must still produce the existing usage/validation output).
- Do not enable Low-tier bandit in CI as part of this issue.

## Acceptance Criteria
- No B101 remains in `scripts/agent/commands` (bandit unfiltered run).
- Existing command tests stay green.

## Testing Expectations
Targeted pytest on the affected command test modules. No full-suite run.

## Documentation Impact
None expected.

## Out of Scope
Repo-wide assert inventory (only the verified two sites are changed); the CI bandit severity floor.

## Dependencies
- `issues/20261221-020100_flowrev004_model-invariant-assert.md` (open) — same posture, workflow side.

## Unresolved Questions
- Whether Low-tier B101 is intentionally tolerated given the `-ll` gate; if not, the explicit-exception form is the fix (`Needs confirmation`).

## AI Implementation Instruction
Pick the signature route only if mypy confirms it removes both asserts without new ignores; otherwise the explicit-`if` route.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-031938
- **Related target files**: `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/utils.py`
