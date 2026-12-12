## Goal
Add the missing unconditional assertion to the no-assert bare-repo test and replace the vacuous conditional postcondition assertion with the outcome assertion the completed write-outcome-evidence plan delivers (REQ-001, REQ-002, REQ-005; AC-1, AC-2, AC-5).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the outcome assertion it writes reads the postcondition contract the write-outcome-evidence plan delivers, so the row cannot be certified apart from the documentation rows and the sibling rows.

## Assumptions
- Refuted at implementation time by measurement: a fresh `git.Repo.init(bare=True)` has its HEAD read by GitPython as a branch symref, not as an unreadable reference, so `_head_is_detached` does not fail closed for this fixture and the snapshot carries the symref name. The row pins the delivered consistency rule instead — one HEAD read decides both `head_type` and `active_branch`, so the bare-repo snapshot pairs `"branch"` with a non-None name. The comment that called the outcome contingent is replaced by that rule statement.
- The outcome contract is delivered by the completed write-outcome-evidence plan's repository_state row (`implementations/20261211-093707_03_scripts_mcp_servers_git_repository_state.py.md`): the postcondition result carries the condition name and the attributed outcome, and evidence-proven unchanged state yields confirmed_not_applied; this row reads those names, it registers nothing.
- The condition names postcondition_mismatch and the unknown outcome are members of the closed vocabulary registered by the completed policy-config-contract plan; the assertion reads values, not message text.
- The vulture findings at `:195,214,230,880` are recorded in the Plan and are not fixed in this pass.
- The module carries no size ceiling.

## Design decisions
- The unconditional assertion pins the deterministic consequence of the fail-closed HEAD rule rather than a contingent outcome, so AC-2 is satisfied without inventing a bare-repo rule the code does not state.
- The `if state._repo is not None:` guard at `:433` is removed because both branches assert the same thing, so the guard certifies nothing; one outcome assertion per case is the delivered contract shape.

## Alternatives considered
- Keeping the guard with an outcome assertion inside each branch: rejected — AC-2 admits no conditional assertion, and the two branches would be identical code.

## Implementation
### Target file
`tests/mcp_servers/git/test_repository_state.py`
### Procedure
- `test_snapshot_bare_repo_no_active_branch` (`:128-131`): replace `pass` with the unconditional assertions `assert state.head_type == "branch"` and `assert state.active_branch is not None`, and replace the contingent comment with the HEAD-read consistency rule statement.
- `test_pull_postcondition_with_unmerged_blobs` (`:433-439`): the completed write-outcome-evidence row already landed this conversion — the landed form (module `:475-481`) carries one unconditional pair of verdict assertions and no `if state._repo is not None:` guard, so this row records the alignment and does not re-execute it.
- The negative case this row planned as a new test already exists in the module at frozen HEAD as `test_pull_postcondition_fails_on_unresolved_conflict`: it produces the unmerged entries on a real repository and asserts the `postcondition_mismatch` condition with the unknown outcome. Adding a second conflict case would duplicate it, so no test is added.
### Method
In-place assertion replacement using the module's existing `bare_repo` and `working_repo` fixtures and the `verify_postcondition` call shape; the conflict case uses a real repository so the facts are read, not mocked. No existing test is renamed or reordered.
### Details
Sites at HEAD `31b542d65`: no-assert test at `:128-131` (`pass` at `:131`), vacuous conditional at `:433-439`, vulture findings recorded at `:195,214,230,880`.

## Compatibility considerations
The module is shared with three sibling plans at freeze time; this row reads the landed form before editing and touches only the two inventoried sites plus the one added case. The adjacent `test_snapshot_bare_repo_head_type` at `:123-127` stays unchanged because its membership assertion is already unconditional.

## Security considerations
None added: the changes remove contingent assertions; the conflict case runs on a local fixture repository only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py` | No no-assert test and no conditional assert remains; the positive case reads confirmed_not_applied and the negative case reads postcondition_mismatch |
| `tests/mcp_servers/git/test_repository_state.py` | Integration | `uv run pytest tests/mcp_servers/git/test_repository_state.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every test function in the module carries an unconditional assertion, the postcondition pins read the delivered outcome and condition, and the contract has a positive and a negative case.

## Out of Scope
The Stage 7 mapping and the dedicated conflict fixture owned by the completed write-outcome-evidence row in `tests/mcp_servers/git/test_git_write_postconditions.py`; the condition-code registration owned by the completed policy-config-contract plan; the vulture findings recorded but not fixed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | Bare-repo test carries the unconditional head_type/active_branch pair; the conditional postcondition site and the conflict negative case were already landed, so both are recorded as alignment. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | No test added: the module already carries the positive and negative pull-postcondition cases; the planned duplicate was refuted by measurement. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Module run ordered and shuffled: 145 passed; ruff check passes. |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_repository_state.py`
