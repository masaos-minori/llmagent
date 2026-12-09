# Fix the API index, simplify the curated design, and run the final Markdown checks

## Priority
Low

## Summary
Correct the endpoint navigation and authorization-header text in the EventBus API index, remove redundant signatures, SQL, and configuration catalogs from curated design pages, and run the final Markdown, link, ADR, and generated-reference drift checks. Covers EVB-L01 and EVB-L03 as `EVB-C06` of the consolidated EventBus review (memo-issue.md).

## Background
- The review reports malformed endpoint templates such as `/dlq//requeue` and `/events//ack` and concatenated authorization-header text in `docs/24_eventbus/eventbus_02_api-reference-index.md`. At the time of filing, the index shows well-formed paths (`POST /dlq/{event_id}/requeue`, `POST /events/{event_id}/ack`, lines 27-28) and a normal `Authorization: Bearer ${ROLE_TOKEN}` block (lines 34-37), and a search for the malformed forms finds none (Evidence: Explicit in docs; the review's claim is refuted for the current text).
- Hand-maintained design pages repeat function signatures, SQL shapes, and config defaults that code, config, and the generated reference already own (Evidence: the review's claim, Needs confirmation).

## Problem
Redundant mechanical inventories in curated design pages increase drift and distract from intent, ownership, and operational boundaries; whether the reported index presentation errors still exist is unconfirmed.

## Reason for Change
These are final editorial and validation tasks that only make sense after the contract changes are settled.

## Implementation Intent
Deliver accurate navigation and a readable current-spec design centered on intent, boundaries, constraints, decisions, and operational cautions, with valid Markdown and no generated-reference drift.

## Target Files or Areas
- `docs/24_eventbus/eventbus_02_api-reference-index.md`
- `docs/24_eventbus/eventbus_00_document-guide.md`

## Required Changes
- EVB-L01: re-verify the route placeholders and the authorization-header text against the production route declarations; fix only what is actually wrong; validate internal links, headings, front matter, tables, and code fences; check terminology across the index and endpoint docs.
- EVB-L03: identify and remove redundant SQL, signatures, and configuration-value catalogs from curated design pages; keep the source of truth, transaction boundaries, recovery constraints, replay floor, authorization rules, and operator cautions; run the Markdown, link, ADR, and generated-reference drift checks and report results and remaining gaps.

## Constraints
- Pages owned by other issues are read-only here: `docs/24_eventbus/eventbus_04_dlq_endpoint.md` and `eventbus_05_dlq_offsets_and_delivery_semantics.md` (owner `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`), `eventbus_06_persistence_schema_and_replay.md` (owner `issues/20261209-110031_evbc004_retention-archive-wal-health.md`), `eventbus_07_configuration-and-operations.md` (owner `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`); request changes from the owner.
- No API behavior change.

## Acceptance Criteria
- AC-1: All endpoint paths are syntactically correct and internal links resolve.
- AC-2: The design pages explain why and where boundaries exist, with no redundant implementation catalog.
- All requirements above have evidence-backed outcomes, and no approved ADR invariant or safety guarantee was changed silently.
- Implementation, tests, and current-spec documentation agree.
- Blocked decisions and missing inputs are listed by repository-relative path.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`, `tools/check_docs_quality.py`, `tools/check_docs_content_policy.py`, the link and front-matter checks, `tools/check_adr_invariant_matrix.py`, and the generated-reference drift check; report each command and result.

## Documentation Impact
Documentation-only: the API index and the document guide; the curated pages the other issues own are edited only through their owners.

## Out of Scope
- Editing pages owned by the other EventBus issues.
- Changing API behavior.

## Dependencies
- Depends on `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`; changes from `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md` through `issues/20261209-110031_evbc004_retention-archive-wal-health.md` must be reflected first.

## Unresolved Questions
- Needs confirmation: whether the reported malformed endpoint templates and concatenated header text exist anywhere in the current docs (the index checked at filing time shows none); if none exist, this part of EVB-L01 is closed as already correct.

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
- **Generated at**: 20261209-110033
- **Related target files**: docs/24_eventbus/eventbus_02_api-reference-index.md, docs/24_eventbus/eventbus_00_document-guide.md
