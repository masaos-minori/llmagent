## Goal
Remove the `dry_run` field from `GitPullRequest` so `git_pull` has no preview argument (REQ-002; AC-2).

## Scope
**Release unit**: declaration and contract tests

The field removal breaks the pins in the same module group, so the model change and its tests cannot be validated apart.

## Assumptions
- The `extra` policy this row depends on is `extra="forbid"`, set on the Git request models by the completed policy-config-contract plan (`implementations/20261211-091411_03_scripts_mcp_servers_git_git_models.py.md`); under that policy an undeclared `dry_run` argument is a typed argument-validation rejection rather than a silently defaulted field.
- The removal applies to `GitPullRequest` only. The other four Git write request models keep their `dry_run` field and their declared capability; only `git_pull` changes.
- The handler stops passing the field in its own row of this Plan; this document does not touch `scripts/mcp_servers/git/git_service.py`.

## Design decisions
- Deleting the field is the single-contract reading of REQ-005: keeping the field with a no-op meaning would leave tool metadata, schema, implementation and tests describing two contracts.
- No default value is preserved, so the generated schema (produced by the completed plan) stops listing `dry_run` for `git_pull` as soon as the field is gone.

## Alternatives considered
- Keeping the field and rejecting `dry_run=True` inside `format_pull`: rejected — under the `forbid` policy the model already rejects the argument, and a formatter-level check would duplicate the validation boundary the completed plan established.

## Implementation
### Target file
`scripts/mcp_servers/git/git_models.py`
### Procedure
Delete the `dry_run` field at `scripts/mcp_servers/git/git_models.py:352-355` from `GitPullRequest` (`:347-356`). No other field, default, or docstring in the model changes.
### Method
Literal field deletion; no import, no validator, no state. The model keeps the `extra="forbid"` config the completed plan added, which is what turns a `dry_run` argument into a `ValidationError`.
### Details
Verified shape at HEAD `7f6e7ee35` (re-verified 2026-12-12): `GitPullRequest` is `git_models.py:347-356` (plan evidence `:217-225`), `remote` at `:350`, required `branch` at `:351`, and `dry_run: bool = Field(default=False, description="When True, perform fetch --dry-run only")` at `:352-355` (plan evidence `:222-225`). After the removal the model has `repo_path`, `remote`, `branch` only. `extra="forbid"` is confirmed, and it comes from `RepoPathMixin` at `:246-254`, which `GitPullRequest` inherits, so the policy applies to all Git request models through the mixin rather than being set on the model itself.

### Companion test files
- `tests/mcp_servers/git/test_git_models.py`
  - Procedure: add `test_git_pull_rejects_dry_run (new)` following the model-contract pattern of `TestWriteRequestBranchRequired` at `tests/mcp_servers/git/test_git_models.py:321-341` (plan evidence `:185-199`): construct `GitPullRequest` with `dry_run=True` and assert `ValidationError`, so the model contract for `git_pull` pins that `dry_run` is not accepted.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_models.py`

## Compatibility considerations
Clients that call `git_pull` with `dry_run: true` now fail argument validation; this is the intended single-contract behavior stated by the Plan's Risks section, and the tool description and the documentation row state that `git_pull` has no preview mode. `tests/mcp_servers/git/test_git_security_compliance.py:401` is an existing consumer that calls `git_pull` with `dry_run=True`; that module is not a target row of this Plan and is owned by the tests-and-docs-sync plan (plan 007), which runs after this plan — its pin must be converted there. Confirmed at `7f6e7ee35`: the pull pins that read `dry_run` through `GitPullRequest` are `test_git_pull_dry_run_skips_dirty_and_detached_checks` at `:541` and `test_dry_run_pull_and_push_skip_dirty_precondition` at `:2376`; both go red by this row because the model now rejects the argument. The remaining `dry_run` pins in that module belong to the other four write tools and stay green. Owner decision recorded on 2026-12-12: leave the red pin and let plan 007's row 1 (`implementations/20261211-131037_1_tests_mcp_servers_git_test_git_security_compliance.py.md`, whose Goal names the pull dry-run pin this Plan invalidates) convert it; this row does not edit that module.

## Security considerations
None added: the change only removes an argument; no validation boundary is weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | `dry_run` is rejected as an extra field for `git_pull` |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
`GitPullRequest` has no `dry_run` field, the companion case asserts the validation rejection, and the model-contract pins of the module pass unchanged.

## Out of Scope
The tool metadata entry, the formatter path, the handler, the documentation row, and the approval-preflight case, which are separate rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | The `dry_run` field is removed from `GitPullRequest`; the model's extra-field policy rejects an argument carrying it. |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | Companion test row executed: `test_git_pull_rejects_dry_run` added to `TestRequestModelExtraPolicy` in `tests/mcp_servers/git/test_git_models.py`. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | `uv run pytest tests/mcp_servers/git/test_git_models.py` passes. Gates pass; diff-cover is 100% on the changed lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation row is another Plan row. |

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
- **Source issue**: `issues/done/20261207-121305_gitreview001_git-pull-preview-ff.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-083348_gitreview001_git-pull-preview-ff.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-124040
- **Related target files**: `scripts/mcp_servers/git/git_models.py`, `tests/mcp_servers/git/test_git_models.py`
