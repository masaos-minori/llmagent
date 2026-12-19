# Decide whether the legacy `context=None` fixture path can be removed from `PreparedToolCall`

## Priority
Medium

## Summary
`PreparedToolCall.context` defaults to `None` with the comment "None only in legacy fixtures", and `tool_call_identity._logical_call_id` returns an empty string for that case; execution and the gateway deny side-effecting calls without a logical call id, so the only purpose of the default is legacy test fixtures.

## Background
`Explicit in code`: the dataclass field default and the empty-string branch exist; the fail-closed denial for missing keys is documented as REQ-005/REQ-007 (`Confirmed by repository evidence`). The identity module exists as a Path C extraction from `tool_runner` per ADR-018.

## Problem
A production dataclass carries a default that exists only for tests, keeping a reachable-but-deny path open; fixtures continue to exercise the legacy shape instead of the real contract (`Explicit in code`, Confidence High).

## Reason for Change
Backward-compat evaluation per the memo batch: decide whether to make the context required and retire the legacy fixture shape.

## Implementation Intent
Owner decision: make `context` required (update fixtures and the empty-string branch), or keep the `None` shape as a documented test contract. If removed, delete the `_logical_call_id` empty-string fallback.

## Target Files or Areas
- `scripts/agent/tool_preparation.py`
- `scripts/agent/tool_call_identity.py`
- `scripts/agent/tool_runner.py` (denial path consumers)
- affected fixtures under `tests/`

## Required Changes
- Apply the decision; if removed, update fixtures to construct a real context and drop the empty-key branch.

## Constraints
- Fail-closed semantics for side-effecting calls must be preserved exactly.
- No change to the approval-grant behavior.

## Acceptance Criteria
- Every decision recorded; if deleted, no `context is None` branch remains in production modules.

## Testing Expectations
Existing deny-path tests plus fixture updates; run the full tool-runtime test group.

## Documentation Impact
The field comment and `tool_call_identity` docstring must match the decision.

## Out of Scope
The idempotency-key contract itself (mcpdl001 REQ-003).

## Dependencies
None.

## Unresolved Questions
How many fixtures depend on the `None` default — `Needs confirmation` (count fixtures before deciding).

## AI Implementation Instruction
Decision-first; preserve the fail-closed denial in every scenario during fixture migration.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215124
- **Related target files**: `scripts/agent/tool_preparation.py`, `scripts/agent/tool_call_identity.py`, `scripts/agent/tool_runner.py`
