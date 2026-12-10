# Strict EventBus configuration validation

## Priority
High

## Summary
Reject malformed EventBus configuration without coercion: booleans in numeric fields, NaN and Infinity in numeric settings, and malformed nested consumer authorization structures, while preserving valid settings and deny-all behavior. Covers EVB-H03 as `EVB-C03` of the consolidated EventBus review (memo-issue.md).

## Background
- The loader validates each known key with `isinstance(value, expected_type)` against a type table (`scripts/eventbus/config.py`, around `_CONFIG_KEY_TYPES`, e.g. `float` and `int` keys); a Python `bool` is an `int` subtype, so `True` passes an `int` check, and no finiteness check exists in the file (Evidence: Explicit in code, `rg` for `isfinite` finds nothing).
- Existing config tests cover strings, ranges, and cross-field constraints; no test mentions booleans or NaN/Infinity for numeric settings (Evidence: Explicit in tests, `rg` over `tests/eventbus/test_eventbus_config.py`).
- Nested consumer authorization shapes need explicit negative tests (Evidence: the review's claim, Needs confirmation).

## Problem
Invalid numeric input (a boolean, NaN, or Infinity) and malformed nested authorization mappings may be accepted and influence runtime policy instead of failing at startup.

## Reason for Change
Startup must reject invalid settings before they influence runtime policy; the gap is independent of the other EventBus issues and can proceed in parallel.

## Implementation Intent
Validate the actual types and finite ranges of all accepted fields before conversion, without coercion that turns invalid input into a seemingly valid value, and preserve valid settings and deny-all behavior.

## Target Files or Areas
- `scripts/eventbus/config.py`
- `tests/eventbus/test_eventbus_config.py`

## Required Changes
- Inventory the integer, float, mapping, and token fields, including defaults and direct dataclass construction.
- Reject `bool` for numeric fields, reject NaN and Infinity, and reject malformed nested consumer authorization structures.
- Avoid coercion of invalid input; keep field-specific error messages.
- Add parameterized invalid-input tests plus positive tests for every current valid configuration.

## Constraints
- Valid TOML, environment token references, and the current cross-field constraints stay supported.
- Deny-all behavior for an unconfigured consumer stays.
- No secret value in an error message.

## Acceptance Criteria
- AC-1: Invalid configuration fails before service startup with a clear field-specific error.
- AC-2: Valid TOML, environment token references, and cross-field constraints keep working.
- All requirements above have evidence-backed outcomes, and no approved ADR invariant or safety guarantee was changed silently.
- Implementation, tests, and current-spec documentation agree.
- Blocked decisions and missing inputs are listed by repository-relative path.

## Testing Expectations
- `uv run pytest tests/eventbus -q/test_eventbus_config.py` with the new parameterized negative cases and the positive cases for all current valid configurations.
- `uv run mypy` over the changed files and the repository lint gates.

## Documentation Impact
Document only the validation guarantees and operator-relevant constraints in the configuration page if they are not already stated.

## Out of Scope
- Retention, DLQ, and authorization-policy changes.
- New configuration keys.

## Dependencies
- No upstream dependency; may proceed in parallel with `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md` and `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`.
- Blocks `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md` only for documentation wording.

## Unresolved Questions
- Needs confirmation: whether nested authorization mapping shapes already have negative tests (the review claims they need explicit ones); verify in `tests/eventbus/test_eventbus_config.py` before adding duplicates.

## AI Implementation Instruction
- Keep the change minimal and limited to the files named under Target Files or Areas; every other repository file is a read-only dependency.
- Do not invent authorization fail-open or fail-closed behavior, archive limits, retention thresholds, or migration rules: where an approval is missing, record the decision as pending and stop.
- Preserve approved ADR decisions and the current safety guarantees; never mark an unapproved change as complete.
- Do not hand-edit guarded generated reference sections; change the manifest or generator and regenerate.
- Record the exact commands run, their exit codes, the changed files, the pending approvals, and the missing evidence in the implementation report (root cause, change rationale, files edited, tests run, documentation changes, compatibility deletions, unresolved items).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-110030
- **Related target files**: scripts/eventbus/config.py, tests/eventbus/test_eventbus_config.py
