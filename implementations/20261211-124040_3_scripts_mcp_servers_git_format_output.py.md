## Goal
Remove the `fetch --dry-run` branch from `format_pull` and make the applied path explicit fetch plus fast-forward with the ambient strategy settings bypassed, raising the typed non-fast-forward rejection with the code non_fast_forward (REQ-003, REQ-004; AC-3, AC-4).

## Scope
**Release unit**: pull contract statement

The implementation, the documented contract, and the test that forces a non-fast-forward state describe one decision; validating this row without the documentation row and its tests leaves the contract unproven.

## Assumptions
- The code non_fast_forward is read from the closed vocabulary through the code-carrying `GitPolicyError` shape the completed policy-config-contract plan defines (`implementations/20261211-091411_02_scripts_mcp_servers_git_errors.py.md`); the name itself was added to that plan's registration enumeration on 2026-12-11 per the UNK-03 recommendation, and this row is a reader, not a registrant.
- The fast-forward decision is taken from the exit status of the ancestry check, not from `git` message text, because message text is not a contract per the completed plan.
- `GitPullRequest.branch` is required and non-empty, so the remote tracking ref name `remote/branch` is well-formed for the ancestry check.

## Design decisions
- Apply with `git merge --ff-only` after an explicit `git fetch` rather than `git pull`, so no `pull` strategy configuration is consulted at all: `pull.rebase`, `pull.ff`, and branch-specific `branch.<name>.rebase` cannot select merge, rebase, or fast-forward when `git pull` is not invoked. The explicit command-line `-c pull.rebase=false` and `-c pull.ff=only` prefix is kept on both subprocess calls as the plan's explicit bypass, so the recorded command shape is the contract the tests pin even if a future change reintroduces a strategy-reading call.
- The ancestry check reads the exit status of `git merge-base --is-ancestor HEAD remote/branch` directly; `_run_git_write` cannot serve it because a nonzero exit status is the expected result of the check, and `_run_git_write` turns nonzero into `GitServiceError`. A small helper carries the same fixed-argv `["git", *argv]`, `shell=False`, own-process-group pattern, so the existing `nosec B603, B607` justification shape is reused rather than duplicated as a new high-risk site.
- The merge-conflict branch leaves the pull contract: `format_pull` no longer runs the post-snapshot `unmerged_blobs()` check, because a fast-forward cannot produce unmerged entries. The pipeline's recorded postcondition for `git_pull` (the remote-ref match, and the `git_pull` conflict branch in `scripts/mcp_servers/git/repository_state.py:215-221`) is a reference file and stays as is; that branch becomes unreachable for `git_pull` under this contract.

## Alternatives considered
- Keeping `git pull` with only `--ff-only`: rejected — `git pull` still reads `pull.rebase` and `pull.ff`, and `branch.<name>.rebase` overrides `pull.rebase` ahead of any `-c` value, so ambient configuration could still select a strategy (AC-3).
- Mapping a nonzero exit status of the pull call to the code by parsing `stderr`: rejected — message text is not a contract per the completed plan, and a parse cannot distinguish a non-fast-forward failure from any other nonzero status.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`
### Procedure
In `format_pull` (`:267-300`): delete the dry-run branch at `:281-286`; keep `_authorize_remote`; build the explicit bypass prefix `["-c", "pull.rebase=false", "-c", "pull.ff=only"]`; run the fetch as `_run_git_write(state, "fetch", prefix + ["fetch", req.remote], timeout)`; add `_fast_forward_ancestor (new)`, which runs `git merge-base --is-ancestor HEAD remote/branch` with the same guarded subprocess pattern and returns the exit status without treating nonzero as failure; when the status is not 0, raise `GitPolicyError("non_fast_forward", "pull is not fast-forward")`; then apply `_run_git_write(state, "pull", prefix + ["merge", "--ff-only", f"{req.remote}/{req.branch}"], timeout)`; delete the post-snapshot conflict block at `:292-298` and keep the existing result-text return.
### Method
Straight-line control flow in `format_pull`: one fetch call, one status read, one typed rejection, one apply call. The helper returns the exit status so the formatter never turns the expected status-1 result into `GitServiceError`. Keep `format_pull` within radon grade B by putting the subprocess status read in the helper rather than expanding the formatter's branch count; the module gains no new high-complexity block.
### Details
Current shape at HEAD `31b542d65`: `format_pull` at B (8) of the module average B (5.07, 15 blocks); dry-run branch `state._repo.git.fetch("--dry-run", req.remote)` at `:281-286`; `pull_args = ["pull", req.remote]` at `:287-290`; conflict block raising `GitServiceError("pull postcondition failed: unresolved merge conflicts remain")` at `:292-298`; `return output or "Already up to date."` at `:299-300`. Module is 12,842 B against the 32,768 B ceiling. Bandit's five low-severity findings are the existing subprocess pattern with its `nosec` justification; the helper reuses the same shape and must not add a new finding.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: delete the two `fetch --dry-run` pins at `:429-450` with the branch they pin; update the applied-path pins at `:452-505` to the new argv order (prefix, fetch, ancestry status, `merge --ff-only`), following the existing `_fake_process` and `_snapshot_returns` helper pattern; add `test_pull_fetch_then_fast_forward_argv (new)` asserting the three subprocess calls, `test_pull_non_fast_forward_rejection_code (new)` asserting `GitPolicyError` with `code == "non_fast_forward"` when the ancestry call exits 1 and that no merge call runs, and `test_pull_bypasses_ambient_branch_config (new)` pinning that the recorded argv carries the explicit `-c` prefix and `--ff-only` while conflicting global, repository, and branch-specific `pull.rebase` and `pull.ff` values are set on the mocked configuration.
  - Validation: `uv run pytest tests/mcp_servers/git/test_format_output.py`

## Compatibility considerations
The argv shape is read by the existing pins, which this row's companion replaces; the changed lines are inside the declared release unit with the documentation row and the non-fast-forward test case. `tests/mcp_servers/git/test_git_security_compliance.py` reads the pull path through the pipeline and is owned by the tests-and-docs-sync plan (plan 007), which runs after this plan. The result text `Already up to date.` is kept so non-asserting consumers of the output string stay stable; message text is not a contract.

## Security considerations
No new subprocess surface: the same fixed-argv, `shell=False`, own-process-group pattern runs the fetch, the status read, and the apply, with the validated remote and branch names only. The remote authorization (`_authorize_remote`) runs before any subprocess call, so no remote access happens before the allowlist check, and no access happens before approval because the tool no longer has a pre-approval path. Credential redaction is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | No `fetch --dry-run` call remains; the applied argv is fast-forward-only with the strategy settings bypassed; a non-fast-forward state raises the typed rejection with the code non_fast_forward |
| `scripts/mcp_servers/git/format_output.py` | Checker | `uv run python tools/check_module_size.py` and `uv run radon cc -s scripts/mcp_servers/git/format_output.py` | Module stays at most 32,768 B; `format_pull` stays within grade B and the module gains no new high-complexity block |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
`format_pull` has no dry-run branch and no conflict check, the applied path is fetch plus `merge --ff-only` with the recorded bypass prefix, the non-fast-forward state is reported as `GitPolicyError` carrying non_fast_forward, and the companion cases pin the argv, the rejection code, and the bypassed ambient configuration.

## Out of Scope
The tool metadata entry, the model field, the handler, the documentation row, and the approval-preflight case, which are separate rows of this Plan; the exception shape and the code registration, which belong to the completed policy-config-contract plan.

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
| 1 | non_fast_forward registration owned by the completed policy-config-contract plan's row (UNK-03); name added to its enumeration per the recommendation | yes | 2026-12-11 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: `issues/done/20261207-121305_gitreview001_git-pull-preview-ff.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-083348_gitreview001_git-pull-preview-ff.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-124040
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `tests/mcp_servers/git/test_format_output.py`
