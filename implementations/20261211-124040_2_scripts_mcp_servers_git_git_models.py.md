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
Delete the `dry_run` field at `scripts/mcp_servers/git/git_models.py:222-225` from `GitPullRequest` (`:217-225`). No other field, default, or docstring in the model changes.
### Method
Literal field deletion; no import, no validator, no state. The model keeps the `extra="forbid"` config the completed plan added, which is what turns a `dry_run` argument into a `ValidationError`.
### Details
Current shape at HEAD `31b542d65`: `remote` (`:220`), `branch` required (`:221`), `dry_run: bool = Field(default=False, description="When True, perform fetch --dry-run only")` at `:222-225`. After the removal the model has `repo_path`, `remote`, `branch` only.

### Companion test files
- `tests/mcp_servers/git/test_git_models.py`
  - Procedure: add `test_git_pull_rejects_dry_run (new)` following the model-contract pattern of `TestWriteRequestBranchRequired` at `tests/mcp_servers/git/test_git_models.py:185-199`: construct `GitPullRequest` with `dry_run=True` and assert `ValidationError`, so the model contract for `git_pull` pins that `dry_run` is not accepted.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_models.py`

## Compatibility considerations
Clients that call `git_pull` with `dry_run: true` now fail argument validation; this is the intended single-contract behavior stated by the Plan's Risks section, and the tool description and the documentation row state that `git_pull` has no preview mode. `tests/mcp_servers/git/test_git_security_compliance.py:401` is an existing consumer that calls `git_pull` with `dry_run=True`; that module is not a target row of this Plan and is owned by the tests-and-docs-sync plan (plan 007), which runs after this plan — its pin must be converted there.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Part of the declared release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion row of this document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation row is another Plan row. |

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
