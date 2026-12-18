## Goal
- Give the store the one capability the shutdown path needs, then delete the write-capable accessor (`REQ-003`).

## Scope
**Release unit**: accessor-removal

- In scope: the `threading` import, a new interrupt method delegating to the store's own helper, and the deletion of the accessor. No execute, commit, fetch or other passthrough is added.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: white-box tests reach the database through the private `store._db` attribute, applied consistently; no read or write passthrough is added to the store. Execution preconditions: the flowrev008 procedures (which add the pending-rows helpers to two test files) and the flowrev012 procedure (typing declarations in the store module header) are executed first.
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): phases 1 to 3 first, each independently green with the accessor still present: 01, then 02 with its companion tests, then 04, 05, 06, then 08, 09 and the companion tests of 10 (retarget onto the private attribute). Then the release unit `accessor-removal` as one pass (phases 4 and 5 cannot be validated alone): 10, 11, 12, 13, 14; one commit for the whole Plan.
- Step 3a re-run at HEAD: the accessor, its one production caller, the coordinator typing and the 20 test lines are as the Plan describes; line numbers in `tests/agent/test_orchestrator.py` and the coordinator drifted by a few lines (locate by content). Overlap judgments (Step 2): the flowrev001, 002, 004, 005, 006, 007, 009, 010, 013, 017 and 019 procedures edit other regions of the same files; compatible, locate by content.


## Design decisions
- Delegation keeps the interrupt armed on the exact connection the facade writes through.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Write the companion tests first (the pending-rows retarget is part of the release unit). 2. Add the import and the method. 3. Delete the accessor. 4. Run the store tests.

### Method
- Add `import threading` to the stdlib group (after the flowrev012 typing import).
- Add `interrupt_when(self, stop: threading.Event | None, *, check_every: int = 1000) -> None` delegating to the private helper's method with `check_every` forwarded, with a docstring naming it the store-level shutdown capability.
- Delete the accessor method and its docstring.

### Details
- The helper import stays (used by the constructor); the file stays under the size gate.

### Companion test files
- `tests/agent/workflow/test_state_store.py`
  - Procedure: in the double-close test use the private helper attribute as the connection; in the resumed-stage test pass the private helper attribute to the stage-begin call; keep the assertions on the same helper instance.
  - Validation: `uv run pytest tests/agent/workflow/test_state_store.py -q`.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`. `rg "get_connection" scripts tests` returns nothing after the whole unit.

## Completion criteria
- The store exposes the capability and no accessor remains (`REQ-003`).

## Out of Scope
- Passthrough methods; the helper's API.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the delegating method | Completed | 20261218-201610 | 20261218-201610 | Confirmed, the file had no threading import, so threading was added to the stdlib group in sorted position after logging. The method delegates to self._db with check_every forwarded and the docstring names it the store-level shutdown capability; the helper import stays for the constructor and the file is under the size gate. |
| 2 | Delete the accessor | Completed | 20261218-201610 | 20261218-201610 | Accessor and its docstring deleted; no execute, commit or fetch passthrough added. rg get_connection over scripts and tests returns nothing after the whole unit. |
| 3 | Run the store tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 26 tests green in the companion file. Companion work recorded here: the double-close test and the resumed-stage test use store._db, assertions unchanged. Plan target row 7 has no standalone procedure document; this companion is its procedure. Mutation evidence is in procedure 12. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-135118_flowrev018_replace-connection-escape-hatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211257_flowrev018_replace-connection-escape-hatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192801
- **Related target files**: `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_state_store.py`