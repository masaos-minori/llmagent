## Goal
Add the missing unconditional assertion to the no-assert posture test, pinning the gate's documented acceptance path (REQ-002; AC-2).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the assertion reads the gate contract the documentation rows state, so validating this row alone certifies nothing.

## Assumptions
- `scripts/mcp_servers/git/git_server.py:523-538` documents the gate rule: it reads only `validated`, returns without raising on a validated posture, and refuses the bind by raising SystemExit otherwise; the acceptance path is therefore an assertable outcome, not an incidental return.
- The negative case `test_empty_allowlist_makes_the_posture_unvalidated` (`:128-133`) already asserts the refusal side through the posture shape, so the module gains its positive-negative pair with one added assertion.
- The module carries no size ceiling (`tools/check_module_size.py` covers `scripts/` only).
- Measured at implementation time: the gate rule drifted to `scripts/mcp_servers/git/git_server.py:615-631` from the frozen `:523-538` through sibling landings; the rule text the row reads (`return` on `validated`, `SystemExit(1)` otherwise) is unchanged.

## Design decisions
- The assertion pins the documented acceptance path of the gate itself rather than a contingent condition, which is the only form that satisfies AC-2 without inventing a Ready rule the module does not state.

## Alternatives considered
- Asserting the derived `ready` payload: rejected — the Ready rule is derived in `make_health_response()` and belongs to another document's contract; the gate's own rule is `validated` only.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_health_posture.py`
### Procedure
In `test_validated_posture_does_not_block_bind` (`:125-126`), replace the bare call with `assert git_server._enforce_posture_gate() is None`, pinning that the gate accepts the validated posture by completing without raising; keep the test name and the class docstring reference to AC-003.
### Method
One assertion added to the existing test; no new imports and no fixture change. No existing test is renamed or reordered.
### Details
Sites at HEAD `31b542d65`: no-assert test at `:125-126`; negative refusal form at `:128-133`; gate rule at `scripts/mcp_servers/git/git_server.py:523-538`.

## Compatibility considerations
The test depends on the module-level posture being validated at import time, which the existing form already assumes; the added assertion makes that assumption explicit rather than changing it.

## Security considerations
None added: the change adds an assertion; no real network or socket access is introduced.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_health_posture.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_health_posture.py` | No no-assert test remains; the positive and negative gate cases both assert |
| `tests/mcp_servers/git/test_git_health_posture.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_health_posture.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
AC-2 holds for the module: every test function carries an unconditional assertion, and the posture gate has an explicit positive and negative pair.

## Out of Scope
The gate implementation itself, which is read-only reference for this Plan; the other test modules, which are separate rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | `test_validated_posture_does_not_block_bind` now asserts `git_server._enforce_posture_gate() is None`; the test name and the class docstring reference are unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | No test added: the row adds the one missing assertion to the existing test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Module run ordered and shuffled: 11 passed both ways; ruff check passes. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-12 | 2026-12-12 | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_git_health_posture.py`
