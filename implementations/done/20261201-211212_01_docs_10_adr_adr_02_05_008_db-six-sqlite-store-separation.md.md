## Goal
- Correct the two `eventbus.sqlite` cells of the Recovery Policy Matrix in ADR-008 to the implemented, verified state recorded by ADR-006 and the ADR Index, and reword the two transaction statements so they do not read as an approved cross-store transaction mechanism (`REQ-001`–`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- Target file: four cell/line edits plus an audit of the other `transaction` occurrences and editorial fixes in the edited sections (`REQ-005`, `REQ-006`).
- Verified against current source in this pass: line 109 (Capacity monitoring row) reads for `eventbus.sqlite` "capacity signals defined by ADR-006 Decision Detail 20 (not yet implemented)"; line 111 (Verification row) reads `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` followed by "retention and capacity are Not verified"; line 246 reads "Composite transactions become necessary"; line 215 reads "Consistency across DBs becomes mandatory; composite transactions become necessary". Every matrix row in that table has 7 columns (lines 104-111), including lines 109 and 111.
- The `transaction` occurrences are at lines 40, 57, 122, 129, 177, 191, 210, 215, 246, 269, 319 (re-checked this pass with `rg -i`); line 319 states `Transaction Boundary: per DB`.
- The ADR Index reports ADR-006 INV-19 to INV-22 as `Confirmed`, including INV-22 (dedicated retention maintenance task; a critical disk shortage or a retention-invariant failure makes readiness false), and reports ADR-008 INV-19 (cross-store `ATTACH`, foreign keys, and schema-qualified access prohibited) as `Partial`. The index is a reference file, not modified here.
- Cited evidence exists: `tests/db/test_db_recovery.py`, `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `tests/eventbus/test_eventbus_health.py`; `test_recover_eventbus_target_is_unsupported` is at `tests/db/test_db_recovery.py:630` and `TestCapacityRetentionSignals` at `tests/eventbus/test_eventbus_health.py:528`. These files are reference only: not run and not changed.

## Assumptions
- Every new evidence statement is taken from ADR-006 Decision Detail 20, INV-22, and its Verification entry, or from the ADR Index; no threshold, metric value, recovery behavior, or compensation algorithm is invented (`REQ-001`).
- The replacement wordings introduce no uppercase normative keyword, so `tools/check_adr_preservation.py` normative-keyword-count check is unaffected — falsifiable by running the tool at implementation time.
- Gate behavior, confirmed from tool source before writing this procedure: the two matrix cells are inside `## Decision` (WARNING category, `_WARNING_SECTIONS` at `tools/check_adr_preservation.py:87-92`) and need a sentence-level mapping; the added backtick `path.py::test` citations in the Verification cell fall under the ERROR rule (`tools/check_adr_preservation.py:11-12`), so that rewrite is expected to report an ERROR by design and MUST be reported, not passed silently; lines 215 and 246 are in `## Alternatives Considered` and `## Consequences`, outside the ERROR/WARNING categories (`REQ-007`).
- The `transaction` audit is not expected to find a conflation that requires a meaning change beyond lines 215 and 246 (`REQ-005`); falsifiable by the audit at implementation time.
- Step 2 start conditions: no blocking Unknown, no open dependency (dependency order: `ready`), no Plan-level target overlap (`check_plan_target_overlaps.py`: no findings). The related `dbdocs001` plan concludes ADR-008 needs no edit, so no ordering conflict exists.

## Design decisions
- Status alignment only: the matrix records what ADR-006 and the ADR Index already record; the consequence wording is aligned with the already-prohibited mechanism rather than with a new mechanism.
- The Recovery Policy Matrix keeps its 7-column form; each concern in the Verification cell cites its own evidence so the recovery prohibition is not conflated with retention, replay floor, or capacity evidence (`REQ-002`).
- The matrix cells are edited, no Decision Detail text (for example DD-26) is altered (`REQ-007`).

## Alternatives considered
- N/A: status-alignment wording change at the matrix and consequence level; no alternative was needed.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

### Procedure
1. Replace the `eventbus.sqlite` cell of the Capacity monitoring row with the implemented-state statement, leaving the other five cells unchanged (`REQ-001`).
2. Replace the `eventbus.sqlite` cell of the Verification row: remove "retention and capacity are Not verified" and separate the evidence by concern (`REQ-002`).
3. Replace the Negative Consequences line and the Alternative C reconsideration condition with the wordings that state cross-store atomic commitment is not available (`REQ-003`, `REQ-004`).
4. Audit the other `transaction` occurrences listed in Scope for database-transaction versus business-operation conflation and fix only editorial conflation (`REQ-005`).
5. Fix spelling, punctuation, capitalization, and article usage in the edited sections; use `cross-store`, `per-DB`, `Non-Blocking`, and the invariant status terms consistently (`REQ-006`).

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the Capacity monitoring row read "not yet
  implemented" for eventbus.sqlite, the Verification row read "retention and capacity are Not verified",
  line 215 read "composite transactions become necessary", line 246 read "Composite transactions become
  necessary", line 319 states Transaction Boundary: per DB, and the listed transaction occurrences resolved
  at lines 40, 57, 122, 129, 177, 191, 210, 215, 246, 269, 319. Every matrix row has 7 columns before and
  after the edit. Positions recorded at procedure generation are pre-change positions; the two matrix cells
  and the two lines are replaced by this cycle. The four cited test paths exist, including
  test_recover_eventbus_target_is_unsupported and TestCapacityRetentionSignals.
- Assumption tested by running the tool: check_adr_preservation.py reports the expected ERROR for the added
  test citation TestCapacityRetentionSignals plus two Decision WARNINGs, one for the matrix cells and one for
  the DD-26 citation that gained an attribution. Sentence-level mapping: the Capacity cell records the
  already-approved ADR-006 Decision Detail 20 capacity-signal levels as implemented, which is the status
  ADR-006 and the ADR Index already record; the Verification cell assigns each concern its own evidence and
  states that the retention and capacity contract is owned by ADR-006, so recovery prohibition is not
  conflated with them; the Negative Consequences line and the Alternative C condition state that atomic
  cross-store commitment is not available and would require an approved mechanism, which agrees with line 319
  Transaction Boundary: per DB and with the cross-store prohibition in Decision Detail 6 and INV-05. The added
  citation is not new evidence: it already appears in the ADR-006 INV-22 Verification row and in the ADR Index
  as Confirmed, so the ERROR is the gate reporting a citation change by design and no approval is required;
  the gate is not asking for approval, so the procedure's stop condition did not trigger.
- Assumption tested by running the tool and corrected: the Details form put all four citations inside one
  backtick pair, which check_adr_invariant_matrix.py parses as a single path and reports as ERROR. Each
  citation must be its own backtick-quoted path::node citation, so the applied cell quotes each path
  individually and keeps the per-concern labels; the gate passes with that form. The gate does not validate a
  path-less citation, so the two file-only citations are not checked for node existence.
- Validation outcome read as scoped: the text search for "not yet implemented" still matches the Capacity row
  because the phrase remains in the five non-EventBus columns, which AC-003 requires to keep their existing
  status; the edited eventbus.sqlite cell contains no such phrase.
- Assumption falsified and resolved by owner decision on 2026-12-02: check_docs_structure.py failed because
  the target file was exactly at its recorded ceiling, 55820 bytes, and the required wording grew it to
  56396. Per the convention documented in tools/_docs_size_exceptions.py the ceiling was re-recorded at the
  accepted size with a dated comment naming this procedure; the gate passes. The wording was not shortened,
  because the cells must carry the evidence statements.
- Out-of-scope discrepancy recorded, not changed: the ADR Index Pipeline Mapping Summary line 262 places
  ADR-006 INV-17 to INV-22 under Not verified, which contradicts its own matrix rows 209-213 that record
  INV-18 to INV-22 as Confirmed. That summary line is the target of procedure 20261201-211650_01, so nothing
  was changed here.
- Step 5 found no editorial defect in the edited sections: the transaction audit found no database-transaction
  versus business-operation conflation beyond lines 215 and 246, and the remaining occurrences all state the
  prohibition or the per-DB boundary, so no additional change was made.

### Method
- Two table-cell rewrites and two line replacements; the row column count and pipe escaping stay as they are.
- Every evidence statement in the rewritten cells is copied from ADR-006 Decision Detail 20, INV-22, or its Verification entry, and each concern keeps its own citation.
- Run the checkers named in the Validation plan and report each result, including the sentence-level mapping for the `## Decision` cells; stop and report if the preservation gate requires an approval for the added test citations.

### Details
- Capacity monitoring cell for `eventbus.sqlite` becomes: `capacity signals defined by ADR-006 Decision Detail 20, implemented in the EventBus health and retention paths; a critical disk shortage or a retention-invariant failure makes readiness false, a warning does not (ADR-008 DD-26)`
- Verification cell for `eventbus.sqlite` becomes: `recovery prohibition: tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported; retention and purge: tests/eventbus/test_eventbus_retention.py; replay floor: tests/eventbus/test_eventbus_replay_floor.py; capacity and readiness: tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals; the EventBus retention and capacity contract is owned by ADR-006`
- Negative Consequences line becomes: `- Cross-store operations cannot commit atomically, so they require application-level idempotency, durable progress tracking, reconciliation, and, where necessary, compensating handling for partial completion`
- Alternative C reconsideration condition becomes: `- **Reconsideration Conditions:** Atomic cross-store consistency becomes mandatory and an approved transaction mechanism is introduced`

## Compatibility considerations
- No code, test, configuration, or ADR index change; the ADR Index is updated by a separate plan (`adrdocs004`), not here.
- The five non-EventBus stores keep their existing status (`REQ-001`, `REQ-006`).

## Security considerations
- N/A: documentation wording change with no security behavior impact.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Text search (`T-001`) | `rg -i -F "not yet implemented" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `rg -i -F "retention and capacity are Not verified" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `rg -i -F "composite transaction" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | No match remains in the edited statements (`AC-001`, `AC-004`) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Cross-section comparison (`T-002`) | Manual review of the revised cells against the ADR-006 INV-19 to INV-22 rows and their Verification entries | Same status and evidence in both documents (`AC-002`) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Path confirmation (`T-003`) | `rg` for each cited test path; do not run or change the tests | Each cited path exists (`AC-002`) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Structure and matrix gates (`T-004`) | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py` | Pass (exit 0); the matrix keeps 7 columns; no invariant identifier changes (`AC-005`, `AC-006`) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Preservation gate, run deliberately for the record (`T-004`) | `uv run python tools/check_adr_preservation.py` | WARNING for the `## Decision` cells with the sentence-level mapping; ERROR expected for the added `path.py::test` citations — report it and stop if the gate requires an approval (`AC-007`) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Path-keyed docs gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` | Pass for all matched rows (`AC-007`) |

## Completion criteria
- The EventBus capacity cell no longer says `not yet implemented` and the verification cell no longer says retention and capacity are unverified (`AC-001`).
- Recovery prohibition is not conflated with retention or capacity verification, and each concern cites its own evidence (`AC-002`).
- The five non-EventBus stores keep their existing status (`AC-003`).
- No current consequence says composite database transactions are necessary, and the wording agrees with per-DB transaction boundaries and the cross-store prohibition (`AC-004`).
- The matrix keeps its 7-column form and renders as a table (`AC-005`).
- No invariant, Decision Detail text, front matter, or generated guard block is changed (`AC-006`).
- The checkers are run and reported, including the sentence-level mapping and any ERROR for the added test citations (`AC-007`).

## Out of Scope
- Capacity monitoring for the other five stores; running or changing the cited tests; the EventBus recovery policy; a distributed transaction, saga, or compensation framework; the six-store separation decision and any invariant; `docs/10_adr/adr_01_index.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-091415 | 20261202-091415 | the two matrix cells and the two lines are replaced; each citation in the Verification cell is its own backtick-quoted path::node citation because a single backtick pair enclosing several paths parses as one citation and fails check_adr_invariant_matrix.py; 7-column form kept |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` and report each result, including the expected preservation ERROR (docs-only row; no test step) | Completed | 20261202-091415 | 20261202-091415 | the three text searches return no match in the edited statements; the fourth still matches the five non-EventBus columns of the Capacity row which AC-003 keeps; the four cited test paths exist; ADR structure, invariant matrix, docs quality, content policy, japanese pass; check_adr_preservation.py reports the expected ERROR for the added citation plus two Decision WARNINGs with the sentence-level mapping recorded in Verification findings; docs structure first failed at the recorded size ceiling and passes after the ceiling was re-recorded at the accepted size by owner decision; coverage gate N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at procedure generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | Doc Change | Pending | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (Capacity cell), `REQ-002` (Verification cell), `REQ-003` (Negative Consequences line), `REQ-004` (Alternative C condition), `REQ-005` (conflation audit), `REQ-006` (editorial consistency), `REQ-007` (matrix form, preserved governance, gate reporting)
- **Source issue**: issues/20261201-174057_adrdocs003_adr-008-eventbus-status.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-193957_adrdocs003_adr-008-eventbus-status.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-211212
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
