## Goal
- Retarget the orchestrator tests from the accessor to the private attribute (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the four row-read sites, the startup-recovery assertion and the spy store override. Everything else stays.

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
`tests/agent/test_orchestrator.py`

### Procedure
1. Replace the four row-read sites. 2. Rewrite the startup assertion. 3. Drop the spy override. 4. Run the file.

### Method
- Locate every site with `rg "get_connection" <file>`; edit in place.

### Details
- Four sites become `orch._state_store._db.fetchall(...)`.
- In the startup-recovery routing test replace the `get_connection` not-called assertion with an assertion that no recorded call on the mocked store starts with `_db`, so construction stays on facade calls.
- Delete the `get_connection` override and its `# type: ignore[override]` from the spy store class.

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
| 1 | Replace the four row-read sites | Completed | 20261218-201610 | 20261218-201610 | Confirmed, four sites only. Lines 726, 981, 991, 1094 in current source (plan cited 722, 977, 987, 1091, drifted by 3) became orch._state_store._db.fetchall with the same query and assertion. |
| 2 | Rewrite the startup assertion and drop the spy override | Completed | 20261218-201610 | 20261218-201610 | Startup assertion replaced by the no-recorded-call-starts-with-_db form, which is stronger than a not-called assertion on a mocked store; the spy override and its type-ignore removed. The startup test stays green because construction reaches only facade calls. |
| 3 | Run the file and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 147 tests green in the file; no get_connection reference remains. Full sequence run once for the run unit at batch end. |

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
- **Related target files**: `tests/agent/test_orchestrator.py`
