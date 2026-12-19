# Remove or use the unused `ctx` parameter of `_report_degraded_refusal`

## Priority
Low

## Summary
`ReplInputLoop._report_degraded_refusal(self, ctx)` does not use `ctx`: the degraded state is read from the session object per REQ-004, and the method only writes a warning and returns the flow value.

## Background
`Explicit in code`: the method body contains no read of `ctx` (`Confirmed by repository evidence`). The call site passes the active context.

## Problem
An unused parameter on a per-turn decision path signals an intended dependency that was dropped, inviting future callers to assume the context matters here (`Explicit in code`, Confidence Medium for intent; High for the fact).

## Reason for Change
Dead parameter on a hot path; decide whether the context is needed by the UNK-01 clearing seam later, then simplify.

## Implementation Intent
Remove the parameter (and update the call site), or document why it is kept for the future clearing seam.

## Target Files or Areas
- `scripts/agent/repl_input_loop.py`

## Required Changes
- Apply the owner's decision: drop the parameter or keep it with an explicit comment.

## Constraints
No behavior change to the refusal itself.

## Acceptance Criteria
- Either the method has no unused parameter, or the kept parameter has a documented reason.

## Testing Expectations
Existing REPL tests keep passing.

## Documentation Impact
None.

## Out of Scope
The UNK-01 clearing seam implementation itself.

## Dependencies
None.

## Unresolved Questions
Whether the clearing seam implementation will need `ctx` — `Needs confirmation`.

## AI Implementation Instruction
Signature-level change only.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215119
- **Related target files**: `scripts/agent/repl_input_loop.py`
