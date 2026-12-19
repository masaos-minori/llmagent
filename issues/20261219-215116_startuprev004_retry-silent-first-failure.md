# `retry_once_with_delay` swallows the first-attempt failure and double-masks the fatal message

## Priority
Medium

## Summary
In `scripts/agent/shared/retry_helper.py`, `retry_once_with_delay` catches the first-attempt exception with `except Exception: pass` and no logging, so a single failure followed by a successful retry leaves no trace. On the second failure it applies `_mask_secrets` twice to the same message.

## Background
`Explicit in code`: the first-attempt handler is a bare `pass`; the second-failure path builds `f"{fatal_prefix} {_mask_secrets(str(retry_err))}"` and then masks the already-masked string again (`Confirmed by repository evidence`).

## Problem
Operators cannot distinguish one failure from two failures; startup diagnostics lose the evidence that a retry was needed (`Explicit in code`, Confidence High). The double masking is redundant work, not a correctness bug.

## Reason for Change
Observability gap on a startup path where retry success is precisely the interesting event; the fix is small and localized.

## Implementation Intent
Log the first-attempt failure at warning level with the masked message, then restructure the second-failure path so masking is applied once.

## Target Files or Areas
- `scripts/agent/shared/retry_helper.py`

## Required Changes
- Add a masked warning log on the first-attempt failure before the retry delay.
- Apply `_mask_secrets` once on the second-failure message.

## Constraints
- Never log unmasked exception text (secrets may appear in exception messages).
- Preserve the type-preserving exception reconstruction (`_rebuild_after_retry`) behavior.

## Acceptance Criteria
- A test shows the first-attempt failure produces one masked log line and the retry result is unchanged.
- A test shows the second-failure message is masked exactly once.

## Testing Expectations
Unit tests for both paths; existing retry-helper tests must keep passing.

## Documentation Impact
Module docstring must mention the first-failure logging.

## Out of Scope
The `skip_first_attempt` semantics; callers' handling of `StartupInterrupted`.

## Dependencies
None.

## Unresolved Questions
The log level for the first failure (warning vs debug) — `Needs confirmation`.

## AI Implementation Instruction
Keep the masking single-sourced through `_mask_secrets` (or its public name per `startuprev003`); do not change exception reconstruction.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215116
- **Related target files**: `scripts/agent/shared/retry_helper.py`
