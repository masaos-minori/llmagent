# Remove repeated classification and lookup code on the approval path

## Priority
Low

## Summary
The approval gate classifies risk twice per call and repeats constants and registry lookups. Consolidate them.

## Background
N/A: covered by Summary
Verification (2026-12-23, adversarial re-check): Confirmed, with one design trap.
- classify_risk() runs twice for an approved non-READ call (once for a READ call). Both runs read the same inputs, so no drift is reachable today; this is maintenance risk, not a bug.
- check_approval() has no production caller outside tool_approval, but tests/agent asserts its bool return at many sites, and ApprovalDecisionType is a string enum, so returning it directly would make a DENIED value truthy at `if not await check_approval(...)`.
- _GITHUB_MUTATION_TOOLS is defined identically in tool_approval.py and tool_policy.py; the optional registry lookup is repeated as listed.

## Problem
- Explicit in code: tool_approval.check_approval() calls classify_risk(), and run_approval_checks() calls it again to derive the grant mode.
- Explicit in code: _GITHUB_MUTATION_TOOLS is defined identically in tool_approval and tool_policy.
- Explicit in code: the pattern 'registry is None or KeyError, then no tool' is written out in tool_policy (several functions), tool_approval._declared_dry_run_capable(), tool_audit._extract_resource_scope() and tool_call_identity._classify_retry_class().

## Reason for Change
The grant mode can drift from the decision that was actually shown to the operator, and each new caller copies the lookup.

## Implementation Intent
Move the body of check_approval() into a private function returning the issued decision (None when denied), keep check_approval() as its bool wrapper, and have run_approval_checks() issue the grant from the private result. Keep one mutation-tool constant and one optional-lookup helper.

## Target Files or Areas
- scripts/agent/tool_approval.py
- scripts/agent/tool_policy.py
- scripts/agent/tool_audit.py
- scripts/agent/tool_call_identity.py
- tests/agent/

## Required Changes
- Add the private decision function, keep check_approval()'s signature and bool result, and drop the second classify_risk() call.
- Define the GitHub mutation set once, in tool_policy.
- Add one optional registry lookup helper in tool_policy and use it where a site reads "no registry or KeyError" as "no tool". Do not fold sites whose two branches differ in result.

## Constraints
Approval, denial and audit results must not change.

## Acceptance Criteria
- classify_risk() runs once per approved call.
- check_approval() still returns a bool and its existing tests pass unchanged.
- rg finds one definition of the mutation set.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
N/A: internal only.

## Out of Scope
Risk rules and tier mapping.

## Dependencies
Run after issues/20261223-003813_mcpcallref005_one-side-effect-predicate.md, which edits tool_policy.py, tool_audit.py and tool_call_identity.py too.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Pure refactor; keep fail-closed branches as they are.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003814
- **Related target files**: scripts/agent/tool_approval.py, scripts/agent/tool_policy.py, scripts/agent/tool_audit.py, scripts/agent/tool_call_identity.py, tests/agent/
