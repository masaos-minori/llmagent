## Goal
- Retarget the child-process script to the private attribute (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: both uses inside the child script string. No store method backdates the creation time, so the private attribute is the consistent seam.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: white-box tests reach the database through the private `store._db` attribute, applied consistently; no read or write passthrough is added to the store. Execution preconditions: the flowrev008 procedures (which add the pending-rows helpers to two test files) and the flowrev012 procedure (typing declarations in the store module header) are executed first.
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): phases 1 to 3 first, each independently green with the accessor still present: 01, then 02 with its companion tests, then 04, 05, 06, then 08, 09 and the companion tests of 10 (retarget onto the private attribute). Then the release unit `accessor-removal` as one pass (phases 4 and 5 cannot be validated alone): 10, 11, 12, 13, 14; one commit for the whole Plan.
- Step 3a re-run at HEAD: the accessor, its one production caller, the coordinator typing and the 20 test lines are as the Plan describes; line numbers in `tests/agent/test_orchestrator.py` and the coordinator drifted by a few lines (locate by content). Overlap judgments (Step 2): the flowrev001, 002, 004, 005, 006, 007, 009, 010, 013, 017 and 019 procedures edit other regions of the same files; compatible, locate by content.


## Design decisions
- Behavior-preserving retarget: every test keeps proving what it proves today; the retarget uses the private attribute consistently.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/integration/test_replay_directive_across_restart.py`

### Procedure
1. Replace both uses inside the string literal. 2. Run the integration test.

### Method
- Locate every site with `rg "get_connection" <file>`; edit in place.

### Details
- The child script runs against a real store; the string literal is edited as text.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No `get_connection` reference remains in the file and the file's tests pass (`REQ-005`).

## Out of Scope
- Any new store read method; other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget both uses in the child script | Completed | 20261218-201610 | 20261218-201610 | Confirmed, both uses inside the child-script string literal (lines 76 and 80) became store._db; the backdating query, the commit and the assertions are unchanged. The string is edited as text, so the child process runs the same code path. |
| 2 | Run the integration test and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 2 integration tests green with -m integration. Full sequence run once for the run unit at batch end. |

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
- **Related target files**: `tests/integration/test_replay_directive_across_restart.py`
