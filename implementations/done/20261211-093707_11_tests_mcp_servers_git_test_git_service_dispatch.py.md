## Goal
Read the exception from the decided module and assert that the dispatch result carries the attributed outcome (REQ-004, one exception module; REQ-005, one value through the propagation).

## Scope
**Release unit**: exception module move

## Assumptions
- Lightweight fill: a test-only row.
- The module docstring says these characterization tests must pass unchanged before and after a structural refactor; this row is the exception, because the import pin is the behaviour the release unit changes.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this module is this row; the sibling plans read the dispatch path but edit their own rows.

## Design decisions
- The import-path case is asserted as a name lookup, not as a message, so the test proves the module decision (AC-4) rather than text.

## Alternatives considered
N/A: test-only row.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_service_dispatch.py`
### Procedure
Change the import of `WriteOutcomeError` to `scripts/mcp_servers/git/errors.py` and add one case that asserts the class this module reads is the one the pipeline raised; keep the existing dispatch outcome assertions and make one of them carry an attributed outcome instead of the fixed mapping.
### Method
The 21 `verify_postcondition`-related assertions read the outcome through dispatch, so they need the structured result the earlier row of this Plan returns; the change is the shape, not the verdicts.
### Details
Current shape at HEAD `31b542d65`: the module imports `WriteOutcomeError` from `scripts/mcp_servers/git/git_service.py` (`:30`), which is where the class is defined today.

## Compatibility considerations
Removing the definition from `scripts/mcp_servers/git/git_service.py` breaks this import, so both changes land in the same commit (the release unit).

## Security considerations
N/A: test-only row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | Dispatch raises the moved class and carries the attributed outcome |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
This module reads the exception from the decided module, and one case proves the dispatch result carries the outcome the postcondition check attributed.

## Out of Scope
The class declaration in `scripts/mcp_servers/git/errors.py` (another row of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the test cases described in Implementation | Completed | 20261211-163816 | 20261211-163816 | Imports moved to errors.py; 22 postcondition doubles replaced with PostconditionResult fixtures carrying explicit facts; the new dispatch case asserts the attributed pair. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163906 | 20261211-163906 | Targeted pytest, ruff, mypy, full suite, coverage xml, diff-cover --fail-under=90 (100% on the git target files), check_module_size. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |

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
- **Requirement ID**: `REQ-004` (one exception module), `REQ-005` (the same value through the propagation)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `tests/mcp_servers/git/test_git_service_dispatch.py`
