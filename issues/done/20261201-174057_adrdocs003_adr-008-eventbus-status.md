# docs(adr-008): synchronize EventBus recovery-matrix status and clarify cross-store transaction consequences

## Priority
High

## Summary
In `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, update the `eventbus.sqlite` cells of the Recovery Policy Matrix to the implemented and verified state recorded by ADR-006 and the ADR Index, and replace "composite transactions become necessary" with wording that matches the ADR's own prohibition of cross-store transactions. Documentation only.

## Background
Evidence (Explicit in docs, 2026-12-01):
- The Capacity monitoring row of the Recovery Policy Matrix (line 109) says, for `eventbus.sqlite`, "capacity signals defined by ADR-006 Decision Detail 20 (not yet implemented)". The ADR Index rows for ADR-006 INV-19 to INV-22 (lines 210-213) are `Confirmed`, including INV-22 (dedicated retention task; a critical disk shortage or retention-invariant failure makes readiness false).
- The Verification row (line 111) for `eventbus.sqlite` lists `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` and then says retention and capacity are not verified.
- Line 246 (Negative Consequences) reads "Composite transactions become necessary", and line 215 (Alternative C) gives "composite transactions become necessary" as a reconsideration condition. The ADR's decision prohibits cross-store `ATTACH`, foreign keys, and transactions (ADR-008 INV-19, index line 220) and relies on per-store transactions, idempotency, and reconciliation.

## Problem
The matrix reports a verified, implemented EventBus capability as not implemented and not verified, and mixes the recovery prohibition with retention and capacity evidence. "Composite transactions become necessary" reads as an approved distributed-transaction mechanism, which the ADR forbids.

## Reason for Change
The three defects are in one ADR and must be reviewed against its central design (six isolated stores, per-store policies, no atomic cross-store transaction). The priority is High because the matrix is the status reference for operators and implementers.

## Implementation Intent
- Capacity cell for `eventbus.sqlite`: replace "not yet implemented" with a statement that ADR-006 owns the EventBus capacity signals and readiness behavior, that the behavior is implemented in the EventBus health and retention paths, and that a critical disk shortage or a retention-invariant failure makes readiness false. Leave the other five stores' status as it is.
- Verification cell for `eventbus.sqlite`: remove "retention and capacity are Not verified" and separate the evidence by concern: recovery prohibition (`tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported`), retention and purge (`tests/eventbus/test_eventbus_retention.py`), replay floor (`tests/eventbus/test_eventbus_replay_floor.py`), capacity and readiness (`tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals`); state that ADR-006 owns the EventBus retention and capacity contract.
- Negative Consequences: "Operations spanning multiple stores cannot commit atomically and therefore require application-level idempotency, durable progress tracking, reconciliation, and, where necessary, compensating handling for partial completion."
- Alternative C: "Atomic cross-store consistency becomes mandatory and an approved transaction mechanism is introduced."
- Fix spelling, punctuation, capitalization, and article usage in the edited sections; use `cross-store`, `per-DB`, `Non-Blocking`, and the invariant status terms consistently.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

## Required Changes
- Edit the two `eventbus.sqlite` cells and the two transaction statements as above, after confirming that each cited test path exists and that each evidence statement matches the ADR-006 Verification rows.
- Review every other occurrence of `transaction` in the ADR so that a database transaction and a business operation are not conflated.

## Constraints
- Preserve the Recovery Policy Matrix column count and pipe escaping; do not wrap cell text in a way that breaks the table.
- Do not invent a threshold, a metric value, a recovery behavior, or a compensation algorithm.
- Do not change the six-store separation decision, the status of the other five stores, or any invariant; the edit must not alter Decision Detail text such as DD-26.
- Preserve front matter, generated guard blocks, and invariant identifiers.

## Acceptance Criteria
- The EventBus capacity cell no longer says `not yet implemented`, and the verification cell no longer says retention and capacity are unverified.
- Recovery prohibition is not conflated with retention or capacity verification, and each concern cites its own evidence.
- The five non-EventBus stores keep their existing status.
- No current consequence says composite database transactions are necessary, and the wording agrees with per-DB transaction boundaries and the prohibition of cross-store `ATTACH`, foreign keys, and transactions.
- The matrix keeps its original number of columns and renders as a table.

## Testing Expectations
- Compare the revised cells with ADR-006 INV-19 to INV-22 and their Verification entries.
- Search the ADR for `not yet implemented`, `retention and capacity are Not verified`, and `composite transaction`.
- Run `tools/check_adr_structure.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_preservation.py`, `tools/check_docs_quality.py`, and `uv run python tools/run_validation_gates.py`; confirm that the table renders with a Markdown parser or the repository check.

## Documentation Impact
This issue is the documentation change; the ADR Index is updated by `adrdocs004`. The `dbdocs001` issue edits this ADR's wording and cross-references for the database classification model; the two edits touch different sentences and should be applied in either order.

## Out of Scope
- Capacity monitoring for non-EventBus stores, running or changing the cited tests, and changing EventBus recovery policy.
- Designing a distributed transaction, saga, or compensation framework.
- Changing the six-store separation decision.

## Dependencies
- Blocks: issues/20261201-174058_adrdocs004_adr-index-summary.md.
- Related, not blocking: `issues/20261201-173301_dbdocs001_db-canonical-responsibility-model.md` also edits this ADR (wording and cross-references only).

## Unresolved Questions
- 不明: whether `tools/check_adr_preservation.py` treats the changed matrix cells and the changed Negative Consequences line as decision-item changes; the implementer runs it and reports.
- Assumption: the cited test files exist; the implementer confirms with `rg` and does not run or change them.

## AI Implementation Instruction
- Edit only the four statements and the editorial defects of the affected sections; keep the table valid.
- Take every evidence reference from the ADR-006 Verification rows, not from memory.
- Stop and report if a wording change would alter a decision or an invariant.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-174057
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
