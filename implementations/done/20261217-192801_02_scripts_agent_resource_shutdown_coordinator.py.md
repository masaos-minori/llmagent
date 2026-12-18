## Goal
- Type the tracked writers by the capability instead of the concrete helper (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the type-checking import, the tracked-writer field annotation, the registration method parameter (renamed from `db` to `writer`), the two interrupt helper methods' loop variables and the docstring wording. Both `try/except Exception  # noqa: BLE001` guards, their justifications and the label stay.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: white-box tests reach the database through the private `store._db` attribute, applied consistently; no read or write passthrough is added to the store. Execution preconditions: the flowrev008 procedures (which add the pending-rows helpers to two test files) and the flowrev012 procedure (typing declarations in the store module header) are executed first.
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): phases 1 to 3 first, each independently green with the accessor still present: 01, then 02 with its companion tests, then 04, 05, 06, then 08, 09 and the companion tests of 10 (retarget onto the private attribute). Then the release unit `accessor-removal` as one pass (phases 4 and 5 cannot be validated alone): 10, 11, 12, 13, 14; one commit for the whole Plan.
- Step 3a re-run at HEAD: the accessor, its one production caller, the coordinator typing and the 20 test lines are as the Plan describes; line numbers in `tests/agent/test_orchestrator.py` and the coordinator drifted by a few lines (locate by content). Overlap judgments (Step 2): the flowrev001, 002, 004, 005, 006, 007, 009, 010, 013, 017 and 019 procedures edit other regions of the same files; compatible, locate by content.


## Design decisions
- Only `interrupt_when` is called on a registered writer, so the narrow type states the real contract.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/resource_shutdown_coordinator.py`

### Procedure
1. Write the companion test change first. 2. Replace the import. 3. Retype the field, parameter and loops. 4. Reword the docstring. 5. Run the coordinator tests and mypy.

### Method
- `from db.helper import InterruptibleWriter` under the type-checking block instead of the helper import; `_tracked_writers: list[tuple[str, InterruptibleWriter]]`; `register_tracked_writer(self, name: str, writer: InterruptibleWriter)`.
- Afterwards `rg "SQLiteHelper" scripts/agent/resource_shutdown_coordinator.py` returns nothing.

### Details
- Callers pass the registration positionally, so the rename of the parameter is safe.

### Companion test files
- `tests/agent/test_resource_shutdown_coordinator.py`
  - Procedure: change the three `MagicMock(spec=RealHelper)` writers (the registered-writer arming test, the uninterruptible-writer test and the settle-window test) to `MagicMock(spec=InterruptibleWriter)` imported from `db.helper`; keep the `RealHelper` import for the subclass used elsewhere; keep every assertion.
  - Validation: `uv run pytest tests/agent/test_resource_shutdown_coordinator.py -q`; the fakes fail if the coordinator calls anything but `interrupt_when`.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`. `uv run pytest tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repl.py -q`.

## Completion criteria
- The coordinator names no concrete helper and the uninterruptible-writer behavior is unchanged (`REQ-002`).

## Out of Scope
- The close-hook ordering; the write gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Narrow the three test fakes first | Completed | 20261218-201610 | 20261218-201610 | Three fakes retargeted to MagicMock(spec=InterruptibleWriter); the RealHelper import stays for the subclass used at line 564; every assertion unchanged. Red-first is not possible for a spec-only change, so the capability proof was a mutation check on the production side: replacing the interrupt call with writer.commit() failed 2 tests and mypy reported no commit attribute, then reverted. |
| 2 | Retype the import, field, parameter and loops and reword the docstring | Completed | 20261218-201610 | 20261218-201610 | Confirmed. The import was already TYPE_CHECKING-only, at line 43 not 46 (drift). Field annotation, the parameter rename db to writer, both loop variables and the docstring wording as prescribed; no new noqa or type-ignore; rg SQLiteHelper on this file returns nothing. |
| 3 | Run the coordinator tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 37 coordinator tests and 103 repl tests green; format, check and mypy green. Plan target row 3 has no standalone procedure document, this file is its companion procedure; row 7 is the companion of procedure 10, so no row is left unexecuted. |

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
- **Requirement ID**: `REQ-002`, `REQ-006`
- **Source issue**: issues/20261214-135118_flowrev018_replace-connection-escape-hatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211257_flowrev018_replace-connection-escape-hatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192801
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`, `tests/agent/test_resource_shutdown_coordinator.py`