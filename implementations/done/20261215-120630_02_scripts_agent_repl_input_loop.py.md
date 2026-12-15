## Goal
Delete the constant and the unused `loop` parameter (``REQ-001`, `REQ-002``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Delete the constant and the unused `loop` parameter. Not in scope: the other documents of this Plan.

## Assumptions
- `_read_input` never reads `loop` and `_REPL_RESERVED_COMMANDS` is unreferenced in the file (Plan Step 2).
- In the tests, seven of the eight test-local `loop` variables become unused; the one at `test_repl.py:842` stays because the same test patches `loop.run_in_executor`.
- The live owner of the reserved set is `repl.py`; it is untouched.

## Design decisions
- Signature-only change; the race logic is not touched.

## Alternatives considered
Keeping the parameter for future use was rejected: it is dead.

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. Update the companion test calls first. 2. Delete `_REPL_RESERVED_COMMANDS = frozenset(["/exit"])` (line 35). 3. Change `_read_input(self, loop: asyncio.AbstractEventLoop)` to `_read_input(self)` (line 208). 4. Delete `loop = asyncio.get_running_loop()` (line 426) and call `await self._read_input()` (line 434). 5. Keep the `asyncio` import (still used).

### Method
Edit the file, then run the focused tests after each step.

### Details
Docstring mentions at lines 5 and 55 do not quote the signature and stay.

### Companion test files
- `tests/agent/test_repl.py`
  - Procedure: Change the eight `_read_input(loop)` calls (lines 776, 793, 803, 813, 825, 848, 870, 882) to `_read_input()`; delete the test-local `loop = ...` lines at 769, 784, 802, 812, 822, 861, 880; keep the one at 842 (used by `patch.object(loop, "run_in_executor")`). Do not change any assertion.
  - Validation: `uv run pytest tests/agent/test_repl.py -q` passes with the same node count and `uv run ruff check tests/agent/test_repl.py` reports no F841.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_repl.py -q` (same node count as before)
- `uv run ruff check scripts tests` (no F841), `uv run mypy --no-namespace-packages scripts/agent/repl_input_loop.py`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "_REPL_RESERVED_COMMANDS|get_running_loop" scripts/agent/repl_input_loop.py` returns nothing

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- `repl.py`, `tools/check_docs_consistency.py`, the shutdown race logic of `_read_input`, `_repl_loop` control flow.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-172923 | 20261215-172923 | Step2 clean; Files: scripts/agent/repl_input_loop.py, tests/agent/test_repl.py (seven test-local loop variables removed, the one used by the run_in_executor spy kept; 104 nodes before and after) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-172923 | 20261215-172923 |  |
| 3 | Update documentation: none required (private method) | Completed | 20261215-172923 | 20261215-172923 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261214-102122_replrev004_remove-input-loop-residue.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114546_replrev004_remove-input-loop-residue.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120630
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`
