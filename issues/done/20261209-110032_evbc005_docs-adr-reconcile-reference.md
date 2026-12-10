# Reconcile current ADRs, EventBus documentation, and the generated API reference

## Priority
Medium

## Summary
After the implementation issues settle, make the approved current EventBus architecture authoritative in the curated ADR and design pages, remove obsolete implementation narratives while keeping protected ADR evidence, and regenerate the machine-derived API reference instead of hand-editing it. Covers EVB-M04 and EVB-L02 as `EVB-C05` of the consolidated EventBus review (memo-issue.md).

## Background
- ADR-006 lists a retired `scripts/eventbus/db.py` facade that re-exports other functions (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:384`), but `scripts/eventbus/` has no `db.py` and its README describes layered modules (Evidence: Explicit in docs and file listing).
- The generated API manifest still exposes `archive_dlq_record` (`registry/manifests/eventbus_api.yaml:319`) (Evidence: Explicit in code).
- Historical issue names, old requeue descriptions, and resolved alternatives are repeated in current-spec docs and some test comments; the active governance policy may still require ADR alternatives, approval records, and withdrawn evidence, so blanket history deletion is unsafe (Evidence: the review's claim and the policy; Needs confirmation per statement).

## Problem
Curated documents describe a retired facade and old behavior as if current, and incomplete capacity and TTL obligations, which can mislead AI implementers.

## Reason for Change
Correcting the documents together after the implementation issues land avoids stale design claims and repeated edits.

## Implementation Intent
Describe only the approved current architecture and its guarantees, retain mandatory ADR approval evidence, and regenerate machine-derived lists from their source; classify each historical statement as obsolete, current contract, or protected ADR evidence before removing it.

## Target Files or Areas
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- `docs/24_eventbus/eventbus_01_system-overview.md`
- `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
- `scripts/eventbus/README.md`

## Required Changes
- Replace obsolete facade references with the actual layered responsibility boundary.
- Reconcile approved ADR decisions with the confirmed implementation; keep unapproved decisions visibly pending.
- Update the manifest or generator inputs and regenerate the guarded reference content (`docs/24_eventbus/eventbus_08_reference_api.md` is read-only output).
- Remove unnecessary migration narratives and historical issue names from curated docs and stale test docstrings without changing tests' behavior.
- Keep architectural intent, failure modes, constraints, and operator cautions; run the ADR and reference checks.

## Constraints
- Governance-protected ADR content (alternatives, approval records, withdrawn evidence) stays under the active policy.
- Unapproved ADR decisions are not rewritten.
- Generated output is never hand-edited.

## Acceptance Criteria
- AC-1: Current design, code, and generated reference agree without rewriting unapproved ADR decisions.
- AC-2: Current-spec docs do not describe retired functionality as active; protected ADR evidence is intact.
- All requirements above have evidence-backed outcomes, and no approved ADR invariant or safety guarantee was changed silently.
- Implementation, tests, and current-spec documentation agree.
- Blocked decisions and missing inputs are listed by repository-relative path.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_docs_quality.py`, `tools/check_docs_content_policy.py`, and the reference generator with its drift check.

## Documentation Impact
This issue is documentation-only: ADR-006, the system overview, the configuration and operations page, and the EventBus README are updated; the generated reference is regenerated.

## Out of Scope
- Behavior changes (they belong to the implementation issues).
- Editing `docs/24_eventbus/eventbus_08_reference_api.md` by hand.

## Dependencies
- Depends on `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`, `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`, `issues/20261209-110030_evbc003_config-strict-validation.md`, and `issues/20261209-110031_evbc004_retention-archive-wal-health.md`, including their approved decisions.
- Blocks `issues/20261209-110033_evbc006_api-index-final-checks.md`.

## Unresolved Questions
- Needs confirmation: which historical ADR statements the active governance policy (`docs/00_governance/governance_01_documentation-policy.md`) protects; classify before removing any.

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
- **Generated at**: 20261209-110032
- **Related target files**: docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md, docs/24_eventbus/eventbus_01_system-overview.md, docs/24_eventbus/eventbus_07_configuration-and-operations.md, scripts/eventbus/README.md
