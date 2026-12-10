# Authorization TTL failure policy and readiness contract

## Priority
High

## Summary
Obtain an approved rule for what happens to expired authorization grants and to readiness when the TTL sweep fails, then implement and test it while preserving atomic generation publication and least privilege. Covers EVB-H02 as `EVB-C02` of the consolidated EventBus review (memo-issue.md).

## Background
- A rebuild failure preserves the previously published authorization generation; a TTL sweep failure may therefore leave expired grants usable until the next successful sweep (Evidence: reasoning from the review, Needs confirmation).
- The health route already reports sweep states as degraded reasons (`authz_sweep_task_stopped`, `authz_sweep_failing` in `scripts/eventbus/health_route.py:63-70`), and liveness depends on the sweep task running while capacity-only degradation does not change liveness or readiness (`health_route.py:73-77`, `:322`) (Evidence: Explicit in code).
- Existing auth tests prove atomic publication, deny-all consumer grants, and role boundaries; the review states none proves expired-grant behavior after a failed sweep (Evidence: Needs confirmation).

## Problem
Atomic snapshot safety does not by itself establish that expired grants may stay usable after a failed sweep, and a degraded health response can coexist with readiness being true. This is a security and deployment-policy decision, not a code cleanup.

## Reason for Change
The behavior is a security-sensitive policy gap with an open approval, and the readiness contract is coupled to the retention and health work.

## Implementation Intent
Define an explicitly approved expiration and readiness contract that does not confuse atomic snapshot safety with permission to keep expired grants active; implement it only after approval.

## Target Files or Areas
- `scripts/eventbus/auth.py`
- `scripts/eventbus/authz_ttl.py`
- `scripts/eventbus/health_route.py`
- `tests/eventbus/test_eventbus_auth.py`
- `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
- `docs/24_eventbus/eventbus_10_health_endpoint.md`

## Required Changes
- Identify the currently approved ADR-013 rule and record any missing decision as pending.
- Inject a sweep failure after a grant expires and assert the actual authorization and health results.
- Obtain approval for the fail-closed or other behavior before changing runtime decisions.
- Implement the approved rule while preserving atomic generation publication and legitimate consumer and topic grants.
- Test sweep failure, recovery, generation conflict, and no credential leakage.

## Constraints
- No runtime authorization behavior may change before the approval is recorded.
- Atomic generation publication and least privilege stay.
- No credential or token may appear in logs, health bodies, or test output.

## Acceptance Criteria
- AC-1: Expired-grant behavior after a failed sweep is approved and reproducible by tests.
- AC-2: Health and authorization semantics agree; no unapproved fail-open or fail-closed choice is introduced.
- AC-3: Recovery after a successful sweep restores the approved behavior without leaking credentials.
- All requirements above have evidence-backed outcomes, and no approved ADR invariant or safety guarantee was changed silently.
- Implementation, tests, and current-spec documentation agree.
- Blocked decisions and missing inputs are listed by repository-relative path.

## Testing Expectations
- `uv run pytest tests/eventbus -q/test_eventbus_auth.py` plus the generation and TTL tests; add failure-injection cases for sweep failure after expiry, recovery, and generation conflict.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Record the approved expired-grant and readiness rule in ADR-013 and the health endpoint page, keeping unapproved parts visibly pending.

## Out of Scope
- Implementing a fail-open or fail-closed choice before approval.
- Retention, archive, and replay behavior.

## Dependencies
- Blocking prerequisite: an approved ADR-013 decision on expired grants and readiness under sweep failure (path: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`).
- Blocks `issues/20261209-110031_evbc004_retention-archive-wal-health.md` (TTL-specific health behavior) and `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`.

## Unresolved Questions
- 不明: the currently approved ADR-013 rule for expired grants after a failed sweep (the review does not quote it); confirm before implementing.
- 不明: whether readiness must turn false on sweep failure, or only health degrade; this is the owner's approval decision.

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
- **Generated at**: 20261209-110029
- **Related target files**: scripts/eventbus/auth.py, scripts/eventbus/authz_ttl.py, scripts/eventbus/health_route.py, tests/eventbus/test_eventbus_auth.py, docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md, docs/24_eventbus/eventbus_10_health_endpoint.md
