## Goal
- Retarget the file-local pending helper and re-express the raw-connection test against the remaining connection-level capability (`REQ-005`).

## Scope
**Release unit**: accessor-removal

- In scope: the helper added by the flowrev008 procedures and the one test that patches the accessor. The full engine run and the attempt-count assertion stay.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: white-box tests reach the database through the private `store._db` attribute, applied consistently; no read or write passthrough is added to the store. Execution preconditions: the flowrev008 procedures (which add the pending-rows helpers to two test files) and the flowrev012 procedure (typing declarations in the store module header) are executed first.
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): phases 1 to 3 first, each independently green with the accessor still present: 01, then 02 with its companion tests, then 04, 05, 06, then 08, 09 and the companion tests of 10 (retarget onto the private attribute). Then the release unit `accessor-removal` as one pass (phases 4 and 5 cannot be validated alone): 10, 11, 12, 13, 14; one commit for the whole Plan.
- Step 3a re-run at HEAD: the accessor, its one production caller, the coordinator typing and the 20 test lines are as the Plan describes; line numbers in `tests/agent/test_orchestrator.py` and the coordinator drifted by a few lines (locate by content). Overlap judgments (Step 2): the flowrev001, 002, 004, 005, 006, 007, 009, 010, 013, 017 and 019 procedures edit other regions of the same files; compatible, locate by content.


## Design decisions
- The test's property (the engine uses facade paths only) is carried by the one connection-level capability left on the facade.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_engine.py`

### Procedure
1. Retarget the helper. 2. Rename and rewrite the test. 3. Run the file.

### Method
- The helper reads through the private attribute.
- `test_engine_never_arms_writer_interrupt` (new) replaces the raw-connection test and patches `agent.workflow.state_store.StateStore.interrupt_when` with `side_effect=AssertionError(...)`; the full engine run and the attempt-count assertion stay.

### Details
- The patch target exists once the method is added in the same unit.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`. `uv run pytest tests/agent/workflow/test_workflow_engine.py -q`.

## Completion criteria
- The engine test no longer references the accessor and passes (`REQ-005`).

## Out of Scope
- Engine changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the helper | Completed | 20261218-201610 | 20261218-201610 | Confirmed, the file-local helper reads through store._db; the oldest-first order and the mapping through the production reader are unchanged. Its docstring wording was corrected in the same way as procedure 12. |
| 2 | Rewrite the raw-connection test as the interrupt test | Completed | 20261218-201610 | 20261218-201610 | Confirmed. test_engine_never_fetches_raw_connection became test_engine_never_arms_writer_interrupt patching StateStore.interrupt_when with side_effect AssertionError; the full engine run and the attempt-count assertion stay. The patch target resolves once the method exists in the same unit, and the engine does not call it, so the test passes. |
| 3 | Run the file and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 45 tests green in the file. Full sequence run once for the run unit at batch end. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-135118_flowrev018_replace-connection-escape-hatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211257_flowrev018_replace-connection-escape-hatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192801
- **Related target files**: `tests/agent/workflow/test_workflow_engine.py`
