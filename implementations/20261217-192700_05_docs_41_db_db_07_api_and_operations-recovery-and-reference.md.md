## Goal
- Reword the clause that presents recovery report counts as an operator surface so it names the startup recovery summary log line (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one clause in the logical-recovery paragraph. No heading changes (another page links to the anchor).

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: startup recovery is log-only (option 2): the summary log line is the documented record, the attribute stays only as a test observation seam, and nothing is wired to the stats surfaces. Execution preconditions: the flowrev012 procedure is executed first (the classified rows are typed). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests (the tests are written first and the mutation check recorded), then 03, 04, 05 (docs); one commit.
- Step 3a re-run at HEAD: the summary call still sits inside the `if stale:` block next to the commit; the attribute is read only by tests; the docs still name the attribute (three sentences in `agent_03_03` and the ADR, one clause in `db_07`, which now sits in the logical-recovery paragraph). Overlap judgments (Step 2): the flowrev001, 002, 003, 005 and 012 procedures edit other regions of the store module; the flowrev002 and flowrev015 procedures edit other sentences of `agent_03_03`; compatible, locate by content.


## Design decisions
- Intent-level wording only.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure
1. Reword the clause. 2. Run the docs gates.

### Method
- The clause says the startup recovery summary log line carries the reconciled-task count alongside the attempt-recovery counts.

### Details
- The anchor and heading stay.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_japanese.py`; `rg "last_recovery_report" docs`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The clause names the log line (`REQ-006`).

## Out of Scope
- Other paragraphs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the clause | Pending | — | — | |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-135110_flowrev010_wire-recovery-report-reader.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-210618_flowrev010_wire-recovery-report-reader.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192700
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
