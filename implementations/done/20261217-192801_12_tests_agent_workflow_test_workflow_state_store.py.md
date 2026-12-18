## Goal
- Retarget the pending-rows helper, replace the same-instance test with an ownership test and prove the new capability on the store's own connection (`REQ-005`, `REQ-006`).

## Scope
**Release unit**: accessor-removal

- In scope: the helper added by the flowrev008 procedures, the accessor test class and three new tests.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: white-box tests reach the database through the private `store._db` attribute, applied consistently; no read or write passthrough is added to the store. Execution preconditions: the flowrev008 procedures (which add the pending-rows helpers to two test files) and the flowrev012 procedure (typing declarations in the store module header) are executed first.
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): phases 1 to 3 first, each independently green with the accessor still present: 01, then 02 with its companion tests, then 04, 05, 06, then 08, 09 and the companion tests of 10 (retarget onto the private attribute). Then the release unit `accessor-removal` as one pass (phases 4 and 5 cannot be validated alone): 10, 11, 12, 13, 14; one commit for the whole Plan.
- Step 3a re-run at HEAD: the accessor, its one production caller, the coordinator typing and the 20 test lines are as the Plan describes; line numbers in `tests/agent/test_orchestrator.py` and the coordinator drifted by a few lines (locate by content). Overlap judgments (Step 2): the flowrev001, 002, 004, 005, 006, 007, 009, 010, 013, 017 and 019 procedures edit other regions of the same files; compatible, locate by content.


## Design decisions
- The ownership contract (single connection) stays tested; the capability is proven by observable interrupt behavior.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_state_store.py`

### Procedure
1. Retarget the helper. 2. Replace the accessor test with an ownership test. 3. Add the three capability tests. 4. Run the file.

### Method
- Retarget the pending-rows helper (both the fetch and the argument to the state getter) to the private attribute.
- Replace the same-instance test with one asserting the private helper is the open helper the store owns (open after construction, closed after `close()`).
- Add three tests of the store's interrupt method: a pre-set event aborts a statement run through the private helper, `None` lets it complete, and `check_every=0` raises `ValueError`.

### Details
- Mutation checks recorded as evidence: forwarding the wrong argument or arming a different connection makes a new test fail.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`. `uv run pytest tests/agent/workflow -q`.

## Completion criteria
- No accessor test remains and the capability tests pass (`REQ-005`, `REQ-006`).

## Out of Scope
- Passthrough tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the helper and replace the accessor test | Completed | 20261218-201610 | 20261218-201610 | Confirmed. The flowrev008 helper reads through store._db and passes it to get_tool_call_state; TestStateStoreGetConnection replaced by an ownership class asserting the private helper is open after construction and None after close. The helper docstring wording was corrected from public connection to private helper attribute because the helper now uses the private attribute, and the sentence claiming no test passes the private connection was removed as no longer true. |
| 2 | Add the three capability tests | Completed | 20261218-201610 | 20261218-201610 | Three capability tests added in TestStateStoreInterruptWhen; threading and sqlite3 were already imported by the file. A short statement aborts with check_every=1 on this runtime, checked directly against sqlite3, so the abort test is behavior-based rather than introspection-based. |
| 3 | Run the file, the mutation checks and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 65 tests green in the file. Mutation checks as evidence: dropping the check_every forward failed all three tests; delegating to a separate SQLiteHelper instance failed the two behavioural tests. Both reverted; no residue. |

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
- **Requirement ID**: `REQ-005`, `REQ-006`
- **Source issue**: issues/20261214-135118_flowrev018_replace-connection-escape-hatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211257_flowrev018_replace-connection-escape-hatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192801
- **Related target files**: `tests/agent/workflow/test_workflow_state_store.py`
