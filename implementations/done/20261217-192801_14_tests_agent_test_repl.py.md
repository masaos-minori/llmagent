## Goal
- Pin that the production registration passes the store itself (`REQ-004`, `REQ-006`).

## Scope
**Release unit**: accessor-removal

- In scope: one assertion in the existing workflow-store hook test.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: white-box tests reach the database through the private `store._db` attribute, applied consistently; no read or write passthrough is added to the store. Execution preconditions: the flowrev008 procedures (which add the pending-rows helpers to two test files) and the flowrev012 procedure (typing declarations in the store module header) are executed first.
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): phases 1 to 3 first, each independently green with the accessor still present: 01, then 02 with its companion tests, then 04, 05, 06, then 08, 09 and the companion tests of 10 (retarget onto the private attribute). Then the release unit `accessor-removal` as one pass (phases 4 and 5 cannot be validated alone): 10, 11, 12, 13, 14; one commit for the whole Plan.
- Step 3a re-run at HEAD: the accessor, its one production caller, the coordinator typing and the 20 test lines are as the Plan describes; line numbers in `tests/agent/test_orchestrator.py` and the coordinator drifted by a few lines (locate by content). Overlap judgments (Step 2): the flowrev001, 002, 004, 005, 006, 007, 009, 010, 013, 017 and 019 procedures edit other regions of the same files; compatible, locate by content.


## Design decisions
- The test already builds the orchestrator as a mock and reads the shutdown coordinator privately.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/test_repl.py`

### Procedure
1. Add the assertion. 2. Run the file.

### Method
- Assert that the coordinator's tracked-writer list holds exactly one entry whose name is `workflow_store` and whose writer is the orchestrator's store object.

### Details
- Mutation check recorded as evidence: registering a derived handle makes the assertion fail.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`. `uv run pytest tests/agent/test_repl.py -q`.

## Completion criteria
- The registration is pinned (`REQ-004`, `REQ-006`).

## Out of Scope
- Other repl tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the registration assertion | Completed | 20261218-201610 | 20261218-201610 | Confirmed. The assertion pins the tracked-writer list to exactly one entry, workflow_store, whose writer is the orchestrator's store object. The file had no existing tracked-writer pin, as the plan said. |
| 2 | Run the file and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 103 tests green in the file. Mutation check as evidence: registering the derived handle state_store._db instead of the store made this test fail; reverted. Full sequence run once for the run unit at batch end. |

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
- **Requirement ID**: `REQ-004`, `REQ-006`
- **Source issue**: issues/20261214-135118_flowrev018_replace-connection-escape-hatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211257_flowrev018_replace-connection-escape-hatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192801
- **Related target files**: `tests/agent/test_repl.py`
