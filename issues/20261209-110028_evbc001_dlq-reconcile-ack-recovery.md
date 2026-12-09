# DLQ artifact reconciliation, ACK/NACK recovery, and legacy requeue removal

## Priority
High

## Summary
Make every DLQ event that needs a derived artifact reconstructible from SQLite even after it was requeued, prove recovery from a promotion failure after a committed NACK, and remove the legacy `archive_dlq_record` move-to-`requeued/` API once no current caller is proven. Source: consolidated EventBus review (memo-issue.md), covering EVB-H01, EVB-M01, and EVB-M02 as `EVB-C01`.

## Background
- The three tasks share the DLQ and delivery transaction boundary, so one batch avoids editing `scripts/eventbus/dlq.py` and the DLQ tests repeatedly.
- The lineage model keeps the source event in the DLQ after requeue (`scripts/eventbus/dlq_repo.py` creates a child row with `redelivered_from`; `docs/24_eventbus/eventbus_04_dlq_endpoint.md:54` states the original JSON stays in place and `requeued/` is never written by the service) (Evidence: Explicit in docs).
- The reconciliation selection excludes a source event once a `redelivered_from` child exists (`scripts/eventbus/dlq.py:224`, `AND NOT EXISTS (SELECT 1 FROM events d WHERE d.redelivered_from = e.event_id)`) (Evidence: Explicit in code).
- `archive_dlq_record` still exists in source (`scripts/eventbus/dlq.py:536`) and in the generated manifest (`registry/manifests/eventbus_api.yaml:319`); its docstring describes the old move into `requeued/` (Evidence: Explicit in code).
- Tests for requeue lineage exist (`tests/eventbus/test_eventbus_dlq.py:292-298`, `tests/eventbus/test_eventbus_dlq_promotion.py:258-261`); that none restores an artifact after requeue, and that none covers the post-NACK promotion failure window, is the review's claim (Evidence: Strongly implied, Needs confirmation).

## Problem
- A requeued source event may not get its derived DLQ artifact rebuilt after the original JSON is lost, leaving the SQLite source of truth and the derived JSON out of step.
- NACK failure-count commit and the following DLQ promotion are separate transactions, so a promotion failure must be recoverable by the background sweep; the exact post-commit failure window is not proven by a test.
- The legacy archive API contradicts the current lineage model and its complete caller inventory is not yet proven.

## Reason for Change
The three gaps sit in the same code and test files, and the stale legacy API can mislead implementers; fixing them together avoids repeated edits. No time-critical trigger beyond that.

## Implementation Intent
Keep SQLite as the source of truth, preserve lineage and idempotent artifact reconstruction, prove the split-transaction recovery with tests, and delete only compatibility-only code after a caller analysis, without losing operational evidence.

## Target Files or Areas
- `scripts/eventbus/dlq.py`
- `scripts/eventbus/dlq_repo.py`
- `scripts/eventbus/ack_route.py`
- `scripts/eventbus/delivery_repo.py`
- `tests/eventbus/test_eventbus_dlq.py`
- `tests/eventbus/test_eventbus_dlq_outbox.py`
- `tests/eventbus/test_eventbus_ack_nack.py`
- `tests/eventbus/test_eventbus_dlq_promotion.py`
- `registry/manifests/eventbus_api.yaml`
- `docs/24_eventbus/eventbus_03_dlq_operations.md`
- `docs/24_eventbus/eventbus_04_dlq_endpoint.md`
- `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`
- `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md`

## Required Changes
- EVB-H01: trace the reconciliation selection and outbox state for requeued source events; remove only the exclusion that conflicts with the approved lineage contract, without modifying source event state; add a regression that promotes, materializes, requeues, deletes the original JSON, reconciles, and compares canonical bytes; test repeated reconciliation, concurrent worker activity, orphan files, and report-only handling of tampered files.
- EVB-M01: inject a promotion failure immediately after a successful NACK commit; run the background sweep and assert one promotion and one outbox row; verify a repeated attempt key does not increment the failure count, including restart and retry scenarios; clarify the transaction boundaries and error classification in the endpoint design.
- EVB-M02: search all callers and external exports of `archive_dlq_record` and `requeued/` behavior; if unused by current operations, delete the legacy API and compatibility-only paths while retaining current artifact preservation; replace obsolete test assertions and comments with current lineage behavior without deleting useful reconciliation coverage; update the API manifest and regenerate the reference through its generator.

## Constraints
- The approved ADR-006 lineage contract must be verified first and must not be changed here.
- No source event state change; outbox idempotence and report-only mismatch handling stay.
- Do not remove a safety refusal or live behavior while deleting compatibility APIs.

## Acceptance Criteria
- AC-1: A requeued source artifact is rebuilt from SQLite without changing SQLite lineage.
- AC-2: Reconciliation is idempotent and never silently overwrites a mismatched artifact.
- AC-3: A post-commit promotion failure is recoverable by the sweep and does not duplicate counts or artifacts.
- AC-4: No compatibility-only archive move remains; current requeue and audit tests still pass.
- All requirements above have evidence-backed outcomes, and no approved ADR invariant or safety guarantee was changed silently.
- Implementation, tests, and current-spec documentation agree.
- Blocked decisions and missing inputs are listed by repository-relative path.

## Testing Expectations
- `uv run pytest tests/eventbus -q` plus the DLQ, outbox, ack/nack, and promotion test files named above; add the regressions listed under Required Changes.
- `uv run python tools/run_validation_gates.py` after `git add -N` for new files; regenerate the reference with its generator and run the ADR and reference checks.

## Documentation Impact
Update the DLQ operations, endpoint, offsets/delivery, and ACK/NACK pages for the lineage retention, the transaction boundaries and error classification, and the removed legacy API; regenerate the generated API reference instead of editing it.

## Out of Scope
- Changing the approved ADR-006 lineage contract or the per-consumer promotion predicate.
- Retention, archive, and WAL behavior (see the retention issue).
- Hand-editing `docs/24_eventbus/eventbus_08_reference_api.md`.

## Dependencies
- Blocks `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md` (documentation reconciliation reads the final DLQ behavior).
- No upstream dependency; verify the ADR-006 lineage contract first.

## Unresolved Questions
- Needs confirmation: whether any current caller or external export uses `archive_dlq_record` (the review states the caller inventory is unproven).
- Needs confirmation: the review states tests still describe the old `requeued/` directory; a search of `tests/` found no `requeued/` path text (only `dlq.py` docstrings and `eventbus_04_dlq_endpoint.md:54`), so confirm the stale test narrative before editing tests.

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
- **Generated at**: 20261209-110028
- **Related target files**: scripts/eventbus/dlq.py, scripts/eventbus/dlq_repo.py, scripts/eventbus/ack_route.py, scripts/eventbus/delivery_repo.py, tests/eventbus/test_eventbus_dlq.py, tests/eventbus/test_eventbus_dlq_outbox.py, tests/eventbus/test_eventbus_ack_nack.py, tests/eventbus/test_eventbus_dlq_promotion.py, registry/manifests/eventbus_api.yaml, docs/24_eventbus/eventbus_03_dlq_operations.md, docs/24_eventbus/eventbus_04_dlq_endpoint.md, docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md, docs/24_eventbus/eventbus_12_ack_nack_endpoints.md
