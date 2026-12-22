# Implementation procedure: docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md

## Goal
- Name the stale-skip disposition next to the routing status list: a stale-aborted group's files still route to `registered/` with status `moved` while the group reports a plain skip (REQ-002, AC-2).

## Scope
**Release unit**: N/A: no release unit (Plan Release units)

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 at revision bca66ea45e6a — the routing status list at `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:120` verified unchanged; the routing section never uses the word stale (Plan Step 2 check, re-verified on read).
- Cross-plan overlap judgment (`check_plan_target_overlaps.py`): the file is also edited by the ingestrev002 Plan's documentation row (reason-vocabulary sentence, a different paragraph of the same routing area, processed earlier in this batch). Compatible: this document adds one sentence to the status-list paragraph area and touches no vocabulary sentence; line numbers in this procedure predate the 002 edit — locate by the quoted wording, not by line number.
- Owner decision per the Plan's recommended option: document-only route — the doc states the artifact semantics instead of introducing a distinct status value (memo policy: proceed with the recommended proposal; UNK-01 stays non-blocking).

## Design decisions
- Placement: immediately after the sentence explaining `db_committed_routing_pending` in the status-list paragraph (`:120-124`), because that is where the reader learns what a `moved` result means and where the exception to "moved implies inserted rows" belongs — the DB-committed-but-move-failed case is already documented there as the inverse shape.
- Wording covers exactly the REQ-002 contract: files still route to `registered/` with status `moved`, the group reports a plain skip, and the artifact is not evidence of inserted chunks (Plan REQ-002).

## Alternatives considered
- A separate subsection for the stale path: rejected — one sentence in the status paragraph keeps the routing semantics in one reading location (Issue Documentation Impact: operators read routing semantics here).
- Naming the ingest code symbols in the sentence: rejected — the docs keep behavior-level wording; the routing paragraph already names only the `FileRouter.route()` contract.

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- In the status-list paragraph, after the sentence ending "...while its rows are already in the DB.", insert one sentence: a stale-aborted group's chunk files still route to `registered/` with status `moved` while the group reports a plain skip, so a `moved` journal entry is not by itself evidence that chunks were inserted for that generation.
- No other edits in the file; the reason-vocabulary paragraph (edited by the ingestrev002 documentation row) stays untouched by this document.

### Method
- Single-sentence insertion inside the existing paragraph; no new section, no re-explanation of the stale guard (settled semantics, Issue Out of Scope).

### Details
- `rag_02_06` stays untouched: the DB-level stale rule already exists there (Plan Out-of-Scope).

### Companion test files
- None: the row's Related Tests entry is N/A (no test for docs prose).

## Compatibility considerations
- Validate after the ingestrev002 documentation row lands in the same implementation pass so both doc edits pass the docs gates together (shared file).
- The sentence must not contradict the `db_committed_routing_pending` wording: one case is rows-in-DB-without-the-move, the new case is the-move-without-the-rows.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the applicable docs checkers for the changed `docs/` file; Plan Validation plan).
- Manual review of the sentence against the status paragraph (Plan Validation plan).

## Completion criteria
- AC-2: the routing status section names the stale-skip disposition; docs checkers report Pass.

## Out of Scope
- The test (row 1 document); the ragrev016 record close (row 3 document); `rag_02_06`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the stale-skip disposition sentence | Completed | 20261223-075348 | 20261223-075348 | Inserted the stale-skip disposition sentence after the db_committed_routing_pending sentence in the status-list paragraph: moved-without-the-rows is stated as the converse of rows-without-the-move; located by quoted wording, no other edits |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | 20261223-075348 | 20261223-075348 | run_validation_gates fast mode Pass (docs checkers included), validated after the ingestrev002 docs row landed in the same pass |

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
- **Requirement ID**: `REQ-002` (stale-skip disposition documented)
- **Source issue**: `issues/done/20261221-043852_ingestrev003_stale-skip-test-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-180847_ingestrev003_stale-skip-test-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-204325
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
