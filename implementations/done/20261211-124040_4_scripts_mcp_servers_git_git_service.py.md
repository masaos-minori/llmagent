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
In the `git_pull` handler (`scripts/mcp_servers/git/git_service.py:337-370`, plan evidence `:334-359`): delete the `dry_run=args.get("dry_run", False)` line from the `GitPullRequest` construction at `:343`; delete `dry_run=req.dry_run` at `:363` from the `_run_tool` call, letting the helper's default `False` apply. The guards `require_branch_refs` and `require_ok(validate_remote(...))` and the rest of the handler are unchanged.
### Method
Two-line deletion; no import, no signature change. The helper keeps its `dry_run` parameter for the other write tools, so no other handler is touched.
### Details
Verified shape at HEAD `7f6e7ee35` (re-verified 2026-12-12): handler at `:337-370`, request build at `:339-344` with `dry_run` at `:343`, delegation at `:357-370` with `dry_run=req.dry_run` at `:363` (plan evidence `:336-341`/`:353-359` with `:340`/`:358`). Module is 17,646 B against the 32,768 B ceiling.

### Companion test files
- `tests/mcp_servers/git/test_git_service_dispatch.py`
  - Procedure: replace the dry-run fetch pin at `tests/mcp_servers/git/test_git_service_dispatch.py:334` inside `TestGitPull` (`:324-405`) with `test_pull_never_reaches_dry_run_stage (new)`: assert that the pipeline receives `dry_run=False` for a `git_pull` call, following the existing `patch.object(WriteProtectionPipeline, "run", side_effect=fake_run)` capture pattern at `:1189`, and that a `dry_run` argument is rejected by argument validation before the handler runs; update `test_pull_result` at `:368` for the fetch, status read, and `merge --ff-only` calls, and keep `test_denied_by_read_only` at `:325` unchanged. Corrected 2026-12-12: `TestGitPull` holds these three pins only; the config-required pins are `TestNetworkWriteToolsRequireConfig` at `:406-454` and the ref-guard pins are in other classes, so they are read, not edited. The stub `git` fixture `_stub_git` at `:940` resolves the step from the arguments rather than from argument 1, so the timeout pins keep finding the blocking step under the `-c` prefix, and `_fake_process` at `:68` reports `wait()` as the recorded return code so the ancestry status read and the exit-status read agree.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | The two `dry_run` lines are removed from the `git_pull` handler: the model construction and the pipeline argument, so the pipeline receives `dry_run=False` for this tool. The preserved guards are unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | Companion test row executed in `tests/mcp_servers/git/test_git_service_dispatch.py`: `test_dry_run_fetch` replaced by `test_pull_never_reaches_dry_run_stage`, `test_pull_result` updated for the fetch, status read, and `merge --ff-only` calls, `test_denied_by_read_only` unchanged. `_stub_git` resolves the step from the arguments rather than argument 1, and `_fake_process` reports `wait()` as the recorded return code. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` passes (105). Gates pass; diff-cover is 100% on the changed lines. |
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
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`
