# Repair the two git_pull pins the fast-forward-only pull change left unowned

## Priority
High

## Summary
Two cases in `tests/mcp_servers/git/test_git_security_compliance.py` are red at HEAD `32956c952`
because they pin the `git_pull` contract that the gitreview001 landing `d49aa45ce feat(git-mcp):
make git_pull a no-preview fast-forward-only pull` replaced. Neither case is owned by any open or
archived Issue or Plan, and neither is registered in `tools/known_test_failures_baseline.txt`, so
they are the only unattributed reds in the canonical suite. Repair both in the test layer so they
pin the current contract: `git_pull` has no preview capability, and the fast-forward eligibility
read is a local subprocess read that decides on the child's exit status.

## Background
- Measured at HEAD `32956c952` on 2026-12-12 (Operationally observed): `uv run pytest
  tests/mcp_servers/git tests/audit_store tests/mcp_servers/test_audit_redaction.py
  tests/mcp_servers/test_no_legacy_audit_files.py -q -p no:randomly` reports `20 failed, 1127
  passed`, and `uv run python tools/compare_test_baseline.py` reports `known failures: 17`, `new
  failures: 3`. Two of the 3 are the cases this Issue owns; the third,
  `TestGitSecurityCompliance::test_git_pull_dry_run_skips_dirty_and_detached_checks`, is owned by
  `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md` row 1.
- Attribution (Operationally observed, `git show --stat d49aa45ce`): that commit edited
  `git_tools.py`, `git_models.py`, `format_output.py`, `git_service.py`, `docs/22_mcp/mcp_04_05_git.md`,
  and `test_git_models.py`, `test_format_output.py`, `test_git_service_dispatch.py`. No procedure row
  of its Plan (`implementations/done/20261211-124040_*`) targets
  `tests/mcp_servers/git/test_git_security_compliance.py`, so the three pins in that module were left
  behind. `issues/20261212-135730_gittest003_pull-contract-content-test.md` owns the fourth case it
  left behind and is already repaired.
- Case 1 `TestGitSecurityCompliance::test_git_pull_detached_head_allowed` (`:472-513`) failure cause
  (Explicit in code): the case stubs `subprocess.Popen` with `communicate` and `returncode` only, while
  the eligibility read `format_output.py::_fast_forward_ancestor` (`:354-377`) decides eligibility from
  `proc.wait() == 0`. An unset `MagicMock.wait()` is not `0`, so `format_pull` raises
  `GitPolicyError("non_fast_forward", "pull is not fast-forward")` (`:401-402`) before the apply step.
  The case also still passes a `dry_run` argument.
- Case 1 repair, measured at HEAD `32956c952` and then reverted (Operationally observed): adding
  `proc.wait.return_value = 0` and dropping the `dry_run` argument makes the case pass (`1 passed`),
  with its two assertions (`"[DRY RUN]" not in result`, `not reported_codes(result)`) unchanged. The
  case then still verifies what it was written to verify: with `allow_detached_head=true` a
  detached-HEAD pull is not refused by the Stage-5 detached-HEAD precondition.
- Case 2 `TestDryRunAndDetachedHeadLivePath::test_dry_run_pull_and_push_skip_dirty_precondition`
  (`:2382-2473`) failure cause (Explicit in code, plus the captured log line `Tool 'git_pull'
  validation error: Rejection(code='dirty_worktree_denied', ...)`): the case sends `"dry_run": True` for
  `git_pull` and asserts `is_error is not True`. `GitService.git_pull` (`git_service.py:337-366`)
  reads only `repo_path`, `remote`, and `branch` and never passes `dry_run` to `_run_tool()`, unlike
  `git_push` (`git_service.py:369-...`, `dry_run=args.get("dry_run", False)`). With no preview on the
  pull path, Stage 5 runs, and `verify_preconditions()` rejects the dirty worktree the case creates at
  `:2415` — the documented contract (`docs/22_mcp/mcp_04_05_git.md:91`).
- Case 2 repair, measured at HEAD `32956c952` and then reverted (Operationally observed): dropping
  `"dry_run": True` from the `git_pull` arguments and asserting the typed rejection instead
  (`is_error is True` and `dirty_worktree_denied` in the result text), while keeping the `git_push`
  dry-run half and the `repo.is_dirty()` postcheck unchanged, makes the case pass (`1 passed`).
- Related inconsistency, recorded rather than fixed here: `docs/22_mcp/mcp_04_05_git.md:33` states that
  for `git_pull` "its request model has no `dry_run` field, so an argument carrying it is an
  argument-validation rejection". No request model is registered for any Git tool
  (`register_model_validator` in `scripts/mcp_servers/tool_validators.py:49-56` is called only by the
  file servers; `grep -rn "register_model_validator" scripts/mcp_servers/git/` returns nothing), so the
  boundary passes an undeclared argument to the handler, which ignores it. Case 2 therefore must not
  pin an `validation_error` rejection, and this Issue does not add the missing registration.

## Problem
Two passing tests pinned a contract that no longer exists. The guarantees they were written to prove
are unpinned at HEAD: that a permitted detached-HEAD pull is allowed, and that the dry-run skip applies
to `git_push` while `git_pull` has no preview path. Because the two are unregistered, every landing
that measures the suite reports them as new failures, which masks any genuinely new regression.

## Reason for Change
`uv run python tools/run_validation_gates.py` reports `pytest` `Fail` while the suite carries these
reds, and `tools/compare_test_baseline.py` exits 1 on them. Registering them with this Issue as the
reason makes the state explicit until the repair lands, and the repair lands inside the cycle that
already edits the same module for the third case.

## Implementation Intent
Repair both cases' fixture composition and assertions in the test layer only. Give the stub the
interface the eligibility read actually consults, and let the live-path case pin the documented
pull-no-preview contract instead of the removed dry-run skip. No production change, no new seam, no
wider allowlist, and no change to what each case is meant to prove.

## Target Files or Areas
- `tests/mcp_servers/git/test_git_security_compliance.py`
  - `TestGitSecurityCompliance::test_git_pull_detached_head_allowed`
  - `TestDryRunAndDetachedHeadLivePath::test_dry_run_pull_and_push_skip_dirty_precondition`
- `tools/known_test_failures_baseline.txt` (registration of the two ids until the repair lands)

## Required Changes
- Case 1: set `proc.wait.return_value = 0` on the stub the case already installs, and drop the
  `dry_run` argument the pull request model does not declare; keep both assertions and the
  detached-head fixture shape.
- Case 2: drop `"dry_run": True` from the `git_pull` arguments; assert that the pull is refused with
  the `dirty_worktree_denied` condition code and `is_error is True`; keep the `git_push` dry-run half,
  its `is_error is not True` assertion, and the final `repo.is_dirty()` postcheck that proves no
  mutation happened.
- Register both test ids in `tools/known_test_failures_baseline.txt` through
  `uv run python tools/compare_test_baseline.py --add <id> --reason issues/20261212-141625_gittest004_pull-contract-stale-pins.md`,
  one id per call, and remove both entries with `--update` once they pass.
- Re-measure: the module run plus `tools/compare_test_baseline.py` over a Git-scope run.

## Constraints
- MUST NOT change production code under `scripts/mcp_servers/git/` to make either case pass, and MUST
  NOT register a model validator, seam, or hook at the call boundary to serve a test.
- MUST NOT patch the remote-authorization gate out; the accepted remote forms stay `https` and `ssh`
  (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `_ACCEPTED_REMOTE_SCHEMES` in
  `scripts/mcp_servers/git/format_output.py:54`). The `ssh://localhost<tmp_path>` identity case 2
  already builds stays.
- MUST NOT pin the silent-ignore behavior of an undeclared argument as a contract, and MUST NOT assert
  a `validation_error` rejection for it: that rejection is not implemented at the Git boundary (see
  Background).
- MUST NOT skip, xfail, or deselect either case; the baseline registration is temporary bookkeeping
  and is removed by `--update` when the case passes.
- MUST NOT assert `"[DRY RUN]"` text as the pull-contract evidence in either case.

## Acceptance Criteria
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q -p no:randomly` reports 0
  failures for the two cases, and no new failure anywhere in the module.
- `uv run python tools/compare_test_baseline.py` over the Git-scope run reports `new failures: 0` and
  the two entries are removed by `--update`, leaving the 17 known entries owned by
  `issues/20261211-225748_gittest001_git-guard-test-assertions.md` unchanged.
- Case 1 still pins: the detached-HEAD pull is allowed under `allow_detached_head=true` and reports no
  condition code.
- Case 2 still pins: a dirty-worktree `git_pull` is refused with `dirty_worktree_denied`, a
  `dry_run=true` `git_push` on the same repository is not refused, and the repository is still dirty
  afterwards.
- `git diff` shows changes only in `tests/mcp_servers/git/test_git_security_compliance.py` and
  `tools/known_test_failures_baseline.txt`.

## Testing Expectations
- Targeted runs of the two cases, then the whole module with `-p no:randomly` and once in shuffled
  order.
- `uv run pytest tests/mcp_servers/git --junitxml=...` plus `tools/compare_test_baseline.py` to confirm
  `new failures: 0` and the entry removal.
- Lint and type checks for the changed files per `rules/toolchain.md`.

## Documentation Impact
None from this Issue: it changes no production behavior and no documented statement. The
argument-validation claim at `docs/22_mcp/mcp_04_05_git.md:33` that Background records as inconsistent
is not corrected here; `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md` row 8 owns that
document, and the open question is recorded below.

## Out of Scope
- `TestGitSecurityCompliance::test_git_pull_dry_run_skips_dirty_and_detached_checks`, which gitreview007
  row 1 owns.
- `TestEmittedAuditLogContent::test_an_applied_write_record_contains_no_raw_argument_payload_credential_or_remote_url`,
  owned and repaired by `issues/20261212-135730_gittest003_pull-contract-content-test.md`.
- The 17 baseline-registered reds that
  `issues/20261211-225748_gittest001_git-guard-test-assertions.md` owns.
- Registering the Git request models at the call boundary, and any change to
  `docs/22_mcp/mcp_04_05_git.md` or `scripts/mcp_servers/`.

## Dependencies
- `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md` row 1 and its procedure
  `implementations/20261211-131037_1_tests_mcp_servers_git_test_git_security_compliance.py.md`:
  depends on — that procedure edits the same module in the same cycle, and both this Issue's repairs
  land inside its cycle so one landing touches the file.
- `issues/20261212-135730_gittest003_pull-contract-content-test.md`: already landed repair of the fourth
  case in the same module; its baseline ids are none, so nothing to reconcile.
- `issues/20261211-225748_gittest001_git-guard-test-assertions.md`: separate failure group, blocks
  nothing here; the baseline entries must not be merged into one reason.

## Unresolved Questions
- Whether the missing Git model registration (`register_model_validator` for the `git_*` tools) is a
  gap to file as its own Issue, or whether the sentence at `docs/22_mcp/mcp_04_05_git.md:33` should be
  corrected to state that the Git boundary does not validate undeclared arguments. `Needs confirmation`;
  either way the decision belongs to a document or production row, not to this Issue's test edits.

## AI Implementation Instruction
Edit only the two cases and the baseline file. Keep case 1's two assertions and its detached-HEAD shape;
keep case 2's push half and its no-mutation postcheck. Do not touch the dry-run case gitreview007 row 1
owns, do not add a module-level patch or fixture, do not register a validator, and do not widen any
allowlist. If a run reports a failure other than these two cases, stop and report it instead of
extending the edit.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: `implementations/20261211-131037_1_tests_mcp_servers_git_test_git_security_compliance.py.md`
- **Generated at**: 20261212-141625
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
