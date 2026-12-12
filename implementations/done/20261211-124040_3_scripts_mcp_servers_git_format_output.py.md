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
- Merge conflict leaves the pull contract as a state the pull itself can no longer produce: `git merge --ff-only` cannot create unmerged entries. Corrected 2026-12-12: the post-snapshot block in `format_pull` is not a conflict check at current source — it is the Stage 7 verdict read from `reconcile_write()` (`scripts/mcp_servers/git/repository_state.py:557-588`, a reference file this row must not modify), and it raises `WriteOutcomeError` with the condition and outcome the reconciliation attributed. That block is what the documentation row pins as the `git_pull` postcondition, so it stays unchanged; its conflict condition becomes unreachable from the pull path and remains as defense against a conflict state the repository already held before the call. The earlier instruction to delete the block contradicted the documentation row this Plan pins and the reference-file rule, so it is withdrawn.

## Alternatives considered
- Keeping `git pull` with only `--ff-only`: rejected — `git pull` still reads `pull.rebase` and `pull.ff`, and `branch.<name>.rebase` overrides `pull.rebase` ahead of any `-c` value, so ambient configuration could still select a strategy (AC-3).
- Mapping a nonzero exit status of the pull call to the code by parsing `stderr`: rejected — message text is not a contract per the completed plan, and a parse cannot distinguish a non-fast-forward failure from any other nonzero status.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`
### Procedure
In `format_pull` (`scripts/mcp_servers/git/format_output.py:354-389`): delete the dry-run branch at `:368-373`; keep `_authorize_remote` at `:367`; build the explicit bypass prefix `["-c", "pull.rebase=false", "-c", "pull.ff=only"]`; run the fetch as `_run_git_write(state, "fetch", prefix + ["fetch", req.remote], timeout, cfg)`; add `_fast_forward_ancestor (new)`, which runs `git merge-base --is-ancestor HEAD remote/branch` with the same guarded subprocess pattern and returns the exit status without treating nonzero as failure; when the status is not 0, raise `GitPolicyError("non_fast_forward", "pull is not fast-forward")`; then apply `_run_git_write(state, "pull", prefix + ["merge", "--ff-only", f"{req.remote}/{req.branch}"], timeout, cfg)`; keep the post-snapshot reconciliation block at `:379-388` and the existing result-text return unchanged.
### Method
Straight-line control flow in `format_pull`: one fetch call, one status read, one typed rejection, one apply call, then the unchanged reconciliation block. The helper returns the exit status so the formatter never turns the expected status-1 result into `GitServiceError`. Keep `format_pull` within radon grade B by putting the subprocess status read in the helper rather than expanding the formatter's branch count; the module gains no new high-complexity block. The helper runs without a deadline: `git merge-base` is a local read with no remote access, while the fetch and the apply keep the caller's `timeout` and the bounded termination windows, so the existing timeout pins stay inside the network steps. `GitPullRequest.branch` is required, and an empty branch is rejected before the formatter runs: `require_branch_refs()` (`scripts/mcp_servers/git/git_ref_validation.py:146-149`) runs `validate_ref_allowlist()`, which passes an empty ref, then `validate_protected()`, which rejects an empty branch as `validation_error`, so `remote/branch` is a well-formed ref name at the status read.
### Details
Verified shape at HEAD `7f6e7ee35` (re-verified 2026-12-12): `format_pull` is `:354-389`, radon B (8) of the module average B (5.07, 16 blocks); dry-run branch `state._repo.git.fetch("--dry-run", req.remote)` at `:368-373`; `pull_args = ["pull", req.remote]` at `:374-376`; post-snapshot reconciliation at `:379-388` raising `WriteOutcomeError` from `reconcile_write(state, post, "git_pull")` (the plan's evidence recorded a `GitServiceError` conflict block at `:292-298`, which the reconciliation split replaced); `return output or "Already up to date."` at `:389`. Module is 16,395 B against the 32,768 B ceiling. The symbol the plan's radon baseline names at `:240` no longer exists in this module: the remote-ref match is the `git_push` postcondition in `repository_state.py`, and `_reconcile_pull` implements no remote-ref check, so this row cannot state one for `git_pull` in the documentation. Bandit's five low-severity findings are the existing subprocess pattern with its `nosec` justification; the helper reuses the same shape and must not add a new finding.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: delete the two `fetch --dry-run` pins at `tests/mcp_servers/git/test_format_output.py:478-501` with the branch they pin; replace the dry-run authorization pin at `:1048` with the applied-path form `test_pull_refuses_before_the_fetch_can_reach_the_remote (new)` (an unauthorized remote is refused before any subprocess call), keeping the authorization-before-execution assertion it pins; update the applied-path pins at `:502-660` to the new argv order (prefix, fetch, ancestry status, `merge --ff-only`), following the existing `_fake_process` and `_snapshot_returns` helper pattern; add `test_pull_fetch_then_fast_forward_argv (new)` asserting the three subprocess calls, `test_pull_non_fast_forward_rejection_code (new)` asserting `GitPolicyError` with `code == "non_fast_forward"` when the ancestry call exits 1 and that no merge call runs, and `test_pull_bypasses_ambient_branch_config (new)` pinning that the recorded argv carries the explicit `-c` prefix and `--ff-only` while conflicting global, repository, and branch-specific `pull.rebase` and `pull.ff` values are set on the mocked configuration. Keep the `TestFormatPostconditionFailures` pull pins (`:700-735`, which read `unmerged_entry_count` through `reconcile_write`) unchanged, since the reconciliation block stays.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | `format_pull` is the explicit fetch, the ancestry status read through `_fast_forward_ancestor`, the typed `non_fast_forward` rejection, and the `merge --ff-only` apply under the `-c pull.rebase=false -c pull.ff=only` prefix; the post-snapshot reconciliation block is kept, and the dry-run branch is deleted. |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | Companion test row executed in `tests/mcp_servers/git/test_format_output.py`: the dry-run pins are deleted, the applied-path pins are converted to the new argv order, `TestRemoteAuthorization` pins are converted to the form asserting authorization precedes any subprocess call, and `test_pull_fetch_then_fast_forward_argv`, `test_pull_non_fast_forward_rejection_code`, `test_pull_bypasses_ambient_branch_config`, `test_pull_refuses_before_the_fetch_can_reach_the_remote` are added. `TestFormatPostconditionFailures` pull pins unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | `uv run pytest tests/mcp_servers/git/test_format_output.py` passes (64). Module is 18,089 B after the change against the 32,768 B ceiling; `format_pull` is A (5), the module gains no new high-complexity block (its highest block is the pre-existing `remote_identity` C). Gates pass; diff-cover is 100% on the changed lines. The full-suite run reports 25 failures: 21 baselined plus 4 in `tests/mcp_servers/git/test_git_security_compliance.py`, recorded as plan 007 row 1's work per owner decision. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation row is another Plan row. |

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
