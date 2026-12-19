# Decide deletion of the dead `health_url` fallback and hardcoded default health URL

## Priority
Low

## Summary
`HealthChecker.verify_running_async` reads `cfg.health_url` with `getattr(..., _DEFAULT_HEALTH_URL)`, but `McpServerConfig` defines no `health_url` attribute, so the fallback to the hardcoded `http://localhost:8080/health` is the only reachable default; callers already pass `cfg.url + "/health"` explicitly.

## Background
`Explicit in code`: `scripts/shared/mcp_config.py` has no `health_url` (`Confirmed by repository evidence`). The manager call site builds the URL from `cfg.url` (`Explicit in code`). The fallback shape matches a historical lookup, recorded in the checker module itself.

## Problem
A `getattr` default for an attribute that cannot exist is dead code; the hardcoded port 8080 default can silently send a health request to the wrong server when a caller omits `url` (`Explicit in code`, Confidence High).

## Reason for Change
Backward-compat-shape evaluation per the memo batch; remove the dead default or make the default explicit as a required contract.

## Implementation Intent
Owner decision: remove the `getattr` fallback and the default URL constant (callers supply the URL), or keep and document the default. Add a test for the chosen contract.

## Target Files or Areas
- `scripts/agent/http_lifecycle_health_checker.py`

## Required Changes
- Apply the decision: delete the dead fallback or document it, and enforce the chosen caller contract.

## Constraints
- The caller contract (`cfg.url + "/health"`) must not change behavior for current callers.

## Acceptance Criteria
- Either no hardcoded health URL remains, or the default is documented as an intentional contract with a test.

## Testing Expectations
Existing health-checker tests; one test covering the chosen contract.

## Documentation Impact
Module docstring's fallback sentence must match the decision.

## Out of Scope
The timeout resolution path (`get_effective_health_timeout`), which is current behavior.

## Dependencies
None.

## Unresolved Questions
Whether any external caller relies on the default URL — `Needs confirmation`.

## AI Implementation Instruction
Decision-first; implement only after the owner confirms deletion.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215122
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`
