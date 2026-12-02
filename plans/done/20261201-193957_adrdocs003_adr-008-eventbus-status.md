# Plan: docs(adr-008): synchronize EventBus recovery-matrix status and clarify cross-store transaction consequences

## Goal
- Update the two `eventbus.sqlite` cells of the Recovery Policy Matrix to the implemented and verified state recorded by ADR-006 and the ADR Index, and reword the two transaction statements so they do not read as an approved cross-store transaction mechanism.

## Priority
High

## Scope
- **In-Scope**: the `eventbus.sqlite` cells of the Capacity monitoring row (line 109) and the Verification row (line 111), the Negative Consequences line (line 246), the Alternative C Reconsideration Conditions line (line 215), an audit of the other `transaction` occurrences in the ADR, and editorial fixes in the edited sections of `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`.
- **Out-of-Scope**: capacity monitoring for the other five stores, running or changing the cited tests, changing the EventBus recovery policy, designing a distributed transaction, saga, or compensation framework, and changing the six-store separation decision or any invariant.
- **Dependencies**: `N/A: none`. Sequencing note: this Plan blocks `adrdocs004` (ADR Index summary), which must be updated from the corrected source ADR. Related, not blocking: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md` listed this ADR as a possible wording target, but its plan (`plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`) concludes that ADR-008 needs no edit because its count statements already name the scope, so no edit-order conflict with this Plan remains (corrected during this pass from the Step 2 claim; the issue is archived).

## Background
Line 109 says for `eventbus.sqlite`: "capacity signals defined by ADR-006 Decision Detail 20 (not yet implemented)". The ADR Index rows for ADR-006 INV-19 to INV-22 (lines 210-213) are `Confirmed`, including INV-22 (dedicated retention maintenance task; a critical disk shortage or retention-invariant failure makes readiness false), with evidence `tests/eventbus/test_eventbus_retention.py` and `tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals` (the class exists at line 528 of the test file, checked in Step 2). Line 111 cites `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` (confirmed at test file line 630) and then says retention and capacity are Not verified, conflating the recovery prohibition with the verified retention/capacity evidence. Line 246 (Consequences) reads "Composite transactions become necessary" and line 215 (Alternative C) gives "composite transactions become necessary" as a reconsideration condition, which reads as an approved distributed-transaction mechanism while the ADR itself prohibits cross-store `ATTACH`, foreign keys, and transactions (ADR-008 INV-19, index line 220, `Partial`) and relies on per-DB transaction boundaries. All four cited test files exist (checked in Step 2).

## Problem
The matrix reports a verified, implemented EventBus capability as not implemented and not verified, and mixes the recovery prohibition with retention and capacity evidence. "Composite transactions become necessary" contradicts the ADR's own prohibition of cross-store transactions.

## Reason for Change
The matrix is the status reference for operators and implementers; the three defects are in one ADR and must be reviewed against its central design (six isolated stores, per-store policies, no atomic cross-store transaction). Priority High per the issue.

## Implementation Intent
- Capacity cell: state that ADR-006 owns the EventBus capacity signals and readiness behavior, that the behavior is implemented in the EventBus health and retention paths, and that a critical disk shortage or a retention-invariant failure makes readiness false; leave the other five stores' status unchanged.
- Verification cell: remove "retention and capacity are Not verified" and separate the evidence by concern: recovery prohibition (`tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported`), retention and purge (`tests/eventbus/test_eventbus_retention.py`), replay floor (`tests/eventbus/test_eventbus_replay_floor.py`), capacity and readiness (`tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals`); state that ADR-006 owns the EventBus retention and capacity contract.
- Negative Consequences (line 246): the issue's replacement wording — operations spanning multiple stores cannot commit atomically and therefore require application-level idempotency, durable progress tracking, reconciliation, and, where necessary, compensating handling for partial completion.
- Alternative C (line 215): the issue's replacement wording — atomic cross-store consistency becomes mandatory and an approved transaction mechanism is introduced.
- Audit every other occurrence of `transaction` in the ADR (the Step 2 audit found them at lines 40, 57, 122, 129, 177, 191, 210, 215, 246, 269, 319) so that a database transaction and a business operation are not conflated; fix only conflated wording, without changing meaning.
- Editorial fixes in the edited sections; use `cross-store`, `per-DB`, `Non-Blocking`, and the invariant status terms consistently.

## Requirements
- `REQ-001`: Replace the `eventbus.sqlite` Capacity monitoring cell content "not yet implemented" with the implemented-state statement above; take every evidence statement from ADR-006 Decision Detail 20, INV-22, and its Verification entry, not from memory; invent no threshold, metric value, recovery behavior, or compensation algorithm.
- `REQ-002`: Rewrite the `eventbus.sqlite` Verification cell to separate recovery prohibition from retention, replay floor, and capacity/readiness evidence, citing `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported`, `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, and `tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals`; match the ADR-006 Verification rows.
- `REQ-003`: Replace line 246 with the issue's wording that cross-store operations cannot commit atomically and require application-level idempotency, durable progress tracking, reconciliation, and compensating handling for partial completion.
- `REQ-004`: Replace the reconsideration condition at line 215 with the issue's wording that atomic cross-store consistency becomes mandatory and an approved transaction mechanism is introduced.
- `REQ-005`: Audit the other `transaction` occurrences (lines 40, 57, 122, 129, 177, 191, 210, 269, 319 — line numbers from the Step 2 audit) for conflation of a database transaction with a business operation; fix only editorial conflation without changing meaning.
- `REQ-006`: Fix spelling, punctuation, capitalization, and article usage in the edited sections; use `cross-store`, `per-DB`, `Non-Blocking`, and the invariant status terms consistently.
- `REQ-007`: Preserve the Recovery Policy Matrix column count (7 columns per row, confirmed at lines 109 and 111) and pipe escaping; preserve front matter, generated guard blocks, and invariant identifiers; the edit must not alter Decision Detail text such as DD-26; run the checkers in the Validation plan and report results. Gate behavior established from tool source in Step 2: the two matrix cells are inside `## Decision` (`check_adr_preservation.py` WARNING category, `_WARNING_SECTIONS` at `:87-92`), so they require a sentence-level mapping in the change report; the added backtick `path.py::test` citations in the Verification cell fall under the ERROR rule "a backtick-quoted `path.py::test` citation was removed or added" (`check_adr_preservation.py:11-12`), so the cell rewrite will report an ERROR by design at pre-commit comparison — report it and stop if the gate requires an approval, per the issue's instruction. Lines 215 and 246 are in `## Alternatives Considered` and `## Consequences`, outside the ERROR/WARNING section categories.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b validation passed for every row; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify: rewrite the `eventbus.sqlite` cells at lines 109 and 111, replace lines 215 and 246 with the issue's wordings, audit the other `transaction` occurrences, editorial fixes in the edited sections | The matrix contradicts the `Confirmed` ADR Index rows 210-213; lines 215/246 read as an approved cross-store transaction mechanism prohibited by INV-19 (index line 220) | `REQ-001`–`REQ-007` / `AC-001`–`AC-007` | Lines 109, 111, 215, 246 confirmed in Step 2; index rows 210-213 `Confirmed` and row 220 confirmed (Step 2); cited test files exist and `test_recover_eventbus_target_is_unsupported` is at `tests/db/test_db_recovery.py:630`, `TestCapacityRetentionSignals` at `tests/eventbus/test_eventbus_health.py:528` (Step 2); `transaction` occurrence audit done in Step 2; `check_adr_preservation.py:11-12,87-92` gate categories confirmed from tool source (Step 2) | `tests/db/test_db_recovery.py`, `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `tests/eventbus/test_eventbus_health.py` (cited as evidence in the rewritten cell; reference only, not run or changed) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_01_index.md` | The ADR-006 INV-19 to INV-22 rows (210-213) and the ADR-008 INV-19 row (220) are the status and prohibition references the rewritten cells must agree with; not modified by this Plan (updated by the `adrdocs004` issue) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` / `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Decision Detail 20, INV-22, and the Verification rows are the source of every evidence statement for the Capacity and Verification cells; its own status is corrected by the `adrdocs002` issue, which must be applied first if the ADR Index is later reconciled | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` / `REQ-001`, `REQ-002` |
| `tools/check_adr_preservation.py` | Gate-behavior evidence for `REQ-007`: `path.py::test` citation addition is ERROR; `## Decision` text change is WARNING with sentence-level mapping | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` / `REQ-007` |

## Acceptance Criteria
- `AC-001`: The EventBus capacity cell no longer says `not yet implemented`, and the verification cell no longer says retention and capacity are unverified (`REQ-001`, `REQ-002`).
- `AC-002`: Recovery prohibition is not conflated with retention or capacity verification, and each concern cites its own evidence (`REQ-002`).
- `AC-003`: The five non-EventBus stores keep their existing status (`REQ-001`, `REQ-006`).
- `AC-004`: No current consequence says composite database transactions are necessary, and the wording agrees with per-DB transaction boundaries and the prohibition of cross-store `ATTACH`, foreign keys, and transactions (`REQ-003`, `REQ-004`).
- `AC-005`: The matrix keeps its original number of columns and renders as a table (`REQ-007`).
- `AC-006`: No invariant, Decision Detail text, front matter, or generated guard block is changed (`REQ-007`).
- `AC-007`: The checkers in the Validation plan are run and their results reported, including the sentence-level mapping for the `## Decision` cells and any ERROR for the added test citations (`REQ-007`).

## Tests
- `T-001`: Search the ADR for `not yet implemented`, `retention and capacity are Not verified`, and `composite transaction`; none remains in the edited statements (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`).
- `T-002`: Compare the revised cells with ADR-006 INV-19 to INV-22 and their Verification entries (`REQ-002`).
- `T-003`: Confirm each cited test path exists with `rg` (already confirmed in Step 2; re-confirm at implementation time); do not run or change the tests (`REQ-002`).
- `T-004`: Run `tools/check_adr_structure.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_preservation.py`, `tools/check_docs_quality.py`, and `uv run python tools/run_validation_gates.py`; confirm the table renders as a table via the repository check (`REQ-007`).

## Documentation Impact
N/A: this Plan's target file is itself the documentation change; no other document requires updating (the ADR Index is updated by the `adrdocs004` issue).

## Assumptions
- The cited test files exist and are not run or changed; confirmed in Step 2 (`rg`/`ls`), re-confirmed at implementation time.
- The replacement wordings introduce no uppercase normative keyword, so the `check_adr_preservation.py` normative-keyword-count check is unaffected — falsifiable by running the tool at implementation time.
- The `transaction` audit does not find a conflation that requires a meaning change beyond the two lines already in scope; falsifiable by the audit at implementation time (`REQ-005`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/check_adr_preservation.py` treats the changed matrix cells and the changed Negative Consequences line as decision-item changes | None remaining: from tool source, the matrix cells are in `## Decision` → WARNING with sentence-level mapping (`check_adr_preservation.py:19-20,87-92`); the Negative Consequences line (line 246, `## Consequences`) and line 215 (`## Alternatives Considered`) are outside the ERROR/WARNING section categories; however the added `path.py::test` citations in the Verification cell are an ERROR by rule (`:11-12`) | Resolved from tool source (checked in Step 2); confirm by running the tool at implementation time per the issue's instruction and report | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Status-alignment wording change only: each new evidence statement is taken from the ADR-006 Verification rows or the ADR Index, not from memory. The consequence lines are reworded to match the already-recorded prohibition (per-DB transaction boundaries, `Transaction Boundary: per DB` at line 319); no new mechanism, threshold, or algorithm is introduced. The matrix keeps its 7-column form. No design decision is left open.

## Implementation steps
1. **Phase 1: Rewrite the Capacity monitoring cell** (REQ-001; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Replace "not yet implemented" in the `eventbus.sqlite` cell at line 109 with the implemented-state statement; keep the other five cells unchanged (`REQ-001`; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`).
2. **Phase 2: Rewrite the Verification cell** (REQ-002; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Separate the evidence by concern (recovery prohibition, retention and purge, replay floor, capacity and readiness) and state that ADR-006 owns the EventBus retention and capacity contract; keep the 7-column row (`REQ-002`; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`).
3. **Phase 3: Reword the transaction statements** (REQ-003, REQ-004; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Replace line 246 and the line-215 reconsideration condition with the issue's wordings (`REQ-003`, `REQ-004`; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`).
4. **Phase 4: Conflation audit and editorial pass** (REQ-005, REQ-006; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Audit the other `transaction` occurrences for database-transaction/business-operation conflation; fix only editorial conflation (`REQ-005`, `REQ-006`; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`).
   - [ ] Fix spelling, punctuation, capitalization, and article usage in the edited sections; unify the terminology.
5. **Phase 5: Verification and gate report** (REQ-007; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Run `T-001` searches, `T-002` comparison, `T-003` path confirmation, and the `T-004` checkers; report each result, including the sentence-level mapping for the `## Decision` cells; stop and report if the preservation gate requires an approval for the added test citations.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Text search | `rg -i -F "not yet implemented" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` and `rg -i -F "composite transaction" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | No match remains in the edited statements |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | ADR structure gate (includes table rendering) | `uv run python tools/check_adr_structure.py` | Pass (exit 0); the matrix keeps 7 columns |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Preservation gate, run deliberately for the record | `uv run python tools/check_adr_preservation.py` | WARNING for the `## Decision` cells with the sentence-level mapping; ERROR expected for the added `path.py::test` citations — report it and stop if the gate requires an approval |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | ADR invariant matrix | `uv run python tools/check_adr_invariant_matrix.py` | Pass (exit 0) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Docs quality gate | `uv run python tools/check_docs_quality.py` | Pass (exit 0) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Path-keyed gates for the changed docs file | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Risks
- **Risk**: `tools/check_adr_preservation.py` reports an ERROR for the added test citations in the Verification cell (confirmed from tool source), which the issue's "run and report" expectation cannot satisfy mechanically → **Mitigation**: run the gate, report the finding with the sentence-level mapping to the ADR-006 Verification rows, and stop for the owner decision; do not silently pass it.
- **Risk**: the rewritten Capacity cell could state an implemented behavior beyond what ADR-006 records (e.g., a threshold or metric value) → **Mitigation**: take every statement from ADR-006 Decision Detail 20, INV-22, and its Verification entry; add nothing beyond them.
- **Risk**: the `## Decision` matrix-cell change is a WARNING-category decision-item change and the issue forbids altering Decision Detail text such as DD-26 → **Mitigation**: edit only the two matrix cells, keeping DD-26 text intact; the sentence-level mapping names the ADR Index rows as the source of the status change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: rewrite the Capacity monitoring cell (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`) | Completed | — | 20261202-091426 |  |
| 2 | Phase 2: rewrite the Verification cell (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`) | Completed | — | 20261202-091426 |  |
| 3 | Phase 3: reword the transaction statements (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`) | Completed | — | 20261202-091426 |  |
| 4 | Phase 4: conflation audit and editorial pass (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`) | Completed | — | 20261202-091426 |  |
| 5 | Phase 5: verification and gate report (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`) | Completed | — | 20261202-091426 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at plan generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-211212_01_docs_10_adr_adr_02_05_008_db-six-sqlite-store-separation.md.md | 1,2,3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-174057_adrdocs003_adr-008-eventbus-status.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-193957
- **Evidence revision**: c1d689fb64408754975cd5d40b3c0475b0d40f5f
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; line 109 and index rows 210-213 confirmed (Step 2) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 1 | AC-001, AC-003 | T-001, T-002 | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; line 111 confirmed; cited tests exist, `test_recover_eventbus_target_is_unsupported` at `:630` and `TestCapacityRetentionSignals` at `:528` (Step 2) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 2 | AC-001, AC-002 | T-002, T-003 | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; line 246 confirmed (Step 2) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 3 | AC-004 | T-001 | Confirmed by repository evidence |
| REQ-004 | Implementation Intent; line 215 confirmed (Step 2) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 3 | AC-004 | T-001 | Confirmed by repository evidence |
| REQ-005 | Required Changes; occurrence audit completed in Step 2 | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 4 | AC-004 | T-001 | Confirmed by repository evidence |
| REQ-006 | Required Changes | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 4 | AC-003 | T-004 | Explicit in issue |
| REQ-007 | Constraints; gate categories confirmed from tool source (Step 2) | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 5 | AC-005, AC-006, AC-007 | T-004 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-211212 -->
