# Implementation procedure: plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md

## Goal
- Close the ragrev016 plan's Execution Status rows as the side action of landing the stale-skip test, citing the landed test and landed code (REQ-003, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 at revision bca66ea45e6a — the ragrev016 Execution Status rows at `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md:137-141` (Steps 1-4 In Progress, Step 5 Pending) verified unchanged; the missing-test claim re-verified (`rg stale` on `tests/rag/ingestion/test_ingester.py` finds only a comment).
- Landed-code evidence for the close, verified 2026-12-22 at the batch revision and on the deployed copy: `scripts/rag/ingestion/ingester.py:468` (`if commit_result.aborted_stale:` with the skip result), `scripts/rag/ingestion/transaction_commit.py` (`CommitResult.aborted_stale` contract), `tests/rag/ingestion/test_ingestion_freshness.py:581` (guard test), and `grep aborted_stale` matching `/opt/llm/scripts/rag/ingestion/ingester.py` and `/opt/llm/scripts/rag/ingestion/transaction_commit.py` — the Phase 2-3 code and the deployment are real; only the record was never updated (Plan Dependencies: "closed, landed at the code level; only its Execution Status record is open").
- Cross-plan overlap judgment: this file is targeted only by this Plan (`check_plan_target_overlaps.py` reports no overlap); it is a record-only edit, no interaction with ingestrev002/004/005.

## Design decisions
- Close all five Execution Status rows to Done: Steps 2-5 record work that is verifiably landed (code anchors above, deployed copy, guard test); Step 1 cites the test this Plan lands (the ragrev016 AC-3 test), so Done-with-citation is accurate for every row — leaving Step 5 Pending after the deployed copy is confirmed would keep a stale claim in the record (Plan Goal: close the record).
- Citations go in the Notes column, with Completed set to the landing date the implementing pass records: Step 1 cites the new test function name in `tests/rag/ingestion/test_ingester.py` (row 1 document); Steps 2-4 cite the code anchors above; Step 5 cites the deployed-copy verification and the targeted pytest run from this Plan's Phase 4.
- No rewrite of the plan's other sections: the close touches only the Execution Status table rows (Issue Constraint: closing the record is a side action).

## Alternatives considered
- Close only Step 1 and Step 5: rejected — the Issue names the Execution Status rows of the plan, and Steps 2-4 stay In Progress only because the record was never maintained after the code landed.

## Implementation
### Target file
`plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md`

### Procedure
- In the Execution Status table (Steps 1-5), set Status to Done for all five rows and Completed to the implementation date; fill Notes per row as designed:
  - Step 1: landed stale-skip test function name in `tests/rag/ingestion/test_ingester.py` (from the row 1 document) — closes ragrev016 AC-3.
  - Steps 2-4: landed at the 2025-11 ragrev016 implementation; cite the current anchors `scripts/rag/ingestion/etag_manager.py` staleness query, `transaction_commit.py` (`CommitResult.aborted_stale`), `ingester.py` (stale-skip branch), `docs/21_rag/rag_02_06` section 4.9.
  - Step 5: deployed copy verified (`aborted_stale` present in `/opt/llm/scripts/rag/ingestion/ingester.py` and `transaction_commit.py`, 2026-12-22); verification via this Plan's Phase 4 targeted pytest.
- Do not touch the plan's Requirements, Execution Status headers, Blocker Log, or Work Items tables.

### Method
- Five table-row status edits plus Notes text; the file keeps the workitem structure (check_workitem_structure gate).

### Details
- The Phase 4 row text "deployment and verification" already names the deploy hand-off to `skills/deploy/SKILL.md` at the user's decision — the close records that the deployment evidence was confirmed, not a new deploy action.

### Companion test files
- None: the row's Related Tests entry is N/A (no test for plan records).

## Compatibility considerations
- Run after the row 1 test lands (REQ-003's "when the test lands" ordering), within the same implementation pass as the row 1 and row 2 documents.

## Security considerations
- N/A: record maintenance.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_workitem_structure.py --file plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md` (Plan Validation plan).
- Manual review: the Notes cite the landed test and code (Plan Validation plan).

## Completion criteria
- AC-3: the ragrev016 Execution Status rows read Done with the test and landed-code citations; the structure checker reports Pass.

## Out of Scope
- Any change to the ragrev016 plan's requirements or design sections; the test itself (row 1 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Set the five Execution Status rows to Done with citations | Completed | 20261223-075348 | 20261223-075348 | All five Execution Status rows closed with citations (repo status vocabulary Completed, matching close_procedures_batch semantics rather than the doc's loose Done wording): step 1 cites the landed test names, steps 2-4 cite the landed code anchors, step 5 cites the deployed-copy verification (re-confirmed via grep on /opt/llm copies) and the 2026-12-23 targeted pytest; no other section touched |
| 2 | Run `check_workitem_structure.py` on the file | Completed | 20261223-075348 | 20261223-075348 | check_workitem_structure.py reports no findings |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (record close side action)
- **Source issue**: `issues/done/20261221-043852_ingestrev003_stale-skip-test-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-180847_ingestrev003_stale-skip-test-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-204325
- **Related target files**: `plans/done/20261108-170725_ragrev016_stale-recrawl-replaces-content.md`
