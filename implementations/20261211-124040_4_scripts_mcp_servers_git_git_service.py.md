## Goal
Stop passing `dry_run` in the `git_pull` handler so the pull path is always the applied path (REQ-002; AC-2).

## Scope
**Release unit**: declaration and contract tests

The handler change is validated together with the replaced pins in its companion module; the two cannot be checked apart.

## Assumptions
- `dry_run` is removed from `GitPullRequest` by the companion row of this Plan, so the handler no longer has a field to read; a `dry_run` argument reaching dispatch is rejected by argument validation before the handler runs, and that rejection is pinned by the model row, not here.
- `_run_tool` keeps its `dry_run: bool = False` parameter because the other four Git write tools still pass the value; this row removes only the `git_pull` call site's argument, following the parameter's default.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — plan 007 changes the same test module for its assertion-style rows; this row changes only the `git_pull` dispatch pins.

## Design decisions
- The handler stops building `dry_run` into the request and stops passing it to the helper; no guard or branch is added, because the model boundary already rejects the argument and the formatter no longer has a dry-run path.
- The pipeline's dry-run stage stays for the four tools that keep the capability; the assertion added here proves `git_pull` no longer reaches it, not that the stage is removed.

## Alternatives considered
- Passing `dry_run=False` explicitly at the call site: rejected — an explicit `False` keeps the argument in the handler's shape as if the preview mode still existed, contradicting REQ-002's removal wording.

## Implementation
### Target file
`scripts/mcp_servers/git/git_service.py`
### Procedure
In the `git_pull` handler (`:334-359`): delete the `dry_run=args.get("dry_run", False)` line from the `GitPullRequest` construction at `:340`; delete `dry_run=req.dry_run` at `:358` from the `_run_tool` call, letting the helper's default `False` apply. The guards `require_branch_refs` and `require_ok(validate_remote(...))` and the rest of the handler are unchanged.
### Method
Two-line deletion; no import, no signature change. The helper keeps its `dry_run` parameter for the other write tools, so no other handler is touched.
### Details
Current shape at HEAD `31b542d65`: handler at `:334-359`, request build at `:336-341` with `dry_run` at `:340`, delegation at `:353-359` with `dry_run=req.dry_run` at `:358`. Module is 16,811 B against the 32,768 B ceiling.

### Companion test files
- `tests/mcp_servers/git/test_git_service_dispatch.py`
  - Procedure: replace `test_dry_run_fetch` at `tests/mcp_servers/git/test_git_service_dispatch.py:294` inside `TestGitPull` (`:286-360`) with `test_pull_never_reaches_dry_run_stage (new)`: assert that the pipeline receives `dry_run=False` for a `git_pull` call and that a `dry_run` argument is rejected by argument validation before the handler runs; keep the existing config-required and branch-guard pins in the class aligned with the changed handler.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py`

## Compatibility considerations
The existing dry-run pin in the companion class is inverted by this row, which is why the row sits inside the declared release unit. The module's other pins, including the preserved read-only, protected-branch, and serialization assertions (REQ-007, AC-7), pass unchanged. The `[DENIED]`-text pins in this module are converted by plan 007, which runs after this plan; this row does not touch them.

## Security considerations
None added: no guard is removed; the protected-branch, dirty-worktree, allowlist, and remote-authorization checks run before the pipeline call as before.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | The pull path never enters the dry-run pipeline stage; the preserved guards pass unchanged |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The handler passes no `dry_run` value, the companion case pins that the pull path reaches the pipeline as applied, and the preserved-boundary pins pass unchanged (AC-7).

## Out of Scope
The tool metadata entry, the model field, the formatter path, the documentation row, and the approval-preflight case, which are separate rows of this Plan; the `[DENIED]`-text assertion conversion, which is plan 007.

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
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`
