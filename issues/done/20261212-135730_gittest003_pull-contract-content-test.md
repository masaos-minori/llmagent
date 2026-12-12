# Repair the applied-write audit-content case for the fast-forward-only pull contract

## Priority
High

## Summary
One case in `tests/mcp_servers/git/test_git_security_compliance.py`, added by the gitreview005
test landing, is red at HEAD `78b296089` because it encodes the `git_pull` contract that the
gitreview001 landing removed: it sends the `dry_run` argument the request model no longer declares,
and it leaves the repository in a shape the new fast-forward eligibility read answers "not
eligible". Repair the case so it drives the current contract, keeping what it verifies unchanged:
the applied-write audit record carries the masked target and the tool name, and none of the
argument text, payload text, credential, or remote URL.

## Background
- Chronology (Operationally observed, `git log`): `581647cf4 feat(git-mcp): emit one audit record
  per call through the shared guard`, then `9fbd37378 test(mcp): pin the Git call-boundary audit
  branches and redaction forms` added
  `TestEmittedAuditLogContent::test_an_applied_write_record_contains_no_raw_argument_payload_credential_or_remote_url`;
  later `d49aa45ce feat(git-mcp): make git_pull a no-preview fast-forward-only pull` removed
  `dry_run` from `GitPullRequest` (`scripts/mcp_servers/git/git_models.py:347-351`) and added the
  eligibility read that raises `GitPolicyError("non_fast_forward", "pull is not fast-forward")`
  (`scripts/mcp_servers/git/format_output.py:402`). `d49aa45ce` updated
  `test_git_models.py`, `test_format_output.py`, and `test_git_service_dispatch.py`, not the
  compliance module (`git show --stat d49aa45ce`).
- Measured at HEAD `78b296089` on 2026-12-12 (Operationally observed): `uv run pytest
  tests/mcp_servers/git tests/audit_store tests/mcp_servers/test_audit_redaction.py
  tests/mcp_servers/test_no_legacy_audit_files.py -q -p no:randomly` reports `21 failed, 1126
  passed`, and `uv run python tools/compare_test_baseline.py` reports `known failures: 17`, `new
  failures: 4`; this case is one of the 4, the only one inside the gitreview005 landing's own scope.
- Failure shape (Operationally observed): the response body is `{'result': 'non_fast_forward: pull
  is not fast-forward', 'is_error': True, ...}`.
- Two causes, both in the case, not in the implementation (Explicit in code):
  - The case passes `"dry_run": False` to `git_pull`. `GitPullRequest` declares only `remote` and
    `branch`, and `RepoPathMixin` sets `extra="forbid"` (`git_models.py:246-254`), so an undeclared
    argument is a typed argument-validation rejection.
  - The case replaces only the mutating write subprocess, so the eligibility read
    `git merge-base --is-ancestor HEAD <remote>/<branch>` (`format_output.py` `format_pull`, which
    runs the fetch first and the read second) executes against a test repository that has no
    `refs/remotes/origin/<branch>`: in production the fetch that the stub replaces creates that
    ref. The read therefore refuses the pull before the apply step.
- The docstring of the eligibility read states it is a local read with no remote access, so a real
  repository can satisfy it without any stub (Explicit in code).

## Problem
A passing test pinned a contract that no longer exists, so it fails now, and the applied-write
audit-content guarantee it was written to prove (REQ-005/AC-5 on the write path) is unpinned: it is
the only red in the canonical suite that is not already attributed to an open Issue or Plan.

## Reason for Change
It is an unregistered new failure, so the `pytest` row of `uv run python
tools/run_validation_gates.py --full` reports new failures for every landing until it is explained
or fixed, and the write-path content coverage the gitreview005 landing added is currently not
proven.

## Implementation Intent
Repair the case's fixture composition in the test layer only. The repository must be built in the
shape a fast-forward-eligible repository has — create the remote-tracking ref for real so HEAD is
the commit it names — and the call must carry only the arguments the request model declares. The
call boundary, the write pipeline, the reconciliation, and the audit read path stay unchanged, and
so do the assertions. No production seam, no new stub of a local read.

## Target Files or Areas
- `tests/mcp_servers/git/test_git_security_compliance.py`
  (`TestEmittedAuditLogContent::test_an_applied_write_record_contains_no_raw_argument_payload_credential_or_remote_url`)

## Required Changes
- Remove `"dry_run": False` from the `git_pull` arguments the case sends.
- Create the remote-tracking ref for real in the case's repository, pointing it at the commit HEAD
  names, so the eligibility read answers eligible; keep only the network write step stubbed.
- Update the case docstring so it states which two subprocess steps the unreachable remote cannot
  satisfy and why the eligibility read is not stubbed.
- Re-measure: the module run plus `tools/compare_test_baseline.py` over a Git-scope run.

## Constraints
- MUST NOT change production code under `scripts/mcp_servers/git/` to make the case pass, and MUST
  NOT add a seam or hook to the boundary to serve the test.
- MUST NOT patch the remote-authorization gate out; the accepted remote forms stay `https` and
  `ssh` (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `_ACCEPTED_REMOTE_SCHEMES` in
  `scripts/mcp_servers/git/format_output.py`). See
  `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md` for the same rule.
- MUST NOT skip, xfail, deselect, or register the case in `tools/known_test_failures_baseline.txt`
  instead of repairing it.
- The remote the case configures stays an `https` form carrying a fixture-local dummy credential;
  no real credential value belongs in the case or in any output.

## Acceptance Criteria
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q -p no:randomly` reports
  0 failures for `TestEmittedAuditLogContent`.
- `uv run python tools/compare_test_baseline.py` over the Git-scope run reports `new failures: 0`
  for this case, with the 17 known entries unchanged.
- The assertions still pin the same facts: the record carries the masked target form and the tool
  name, and none of the request's argument text, payload text, credential, or remote URL.
- `git diff` shows changes only in `tests/mcp_servers/git/test_git_security_compliance.py`.

## Testing Expectations
- Targeted run of the module, plus the JUnit-XML baseline comparison through
  `tools/compare_test_baseline.py`.
- Lint and type checks for the changed file per `rules/toolchain.md`.
- No new test is added: the case is repaired, not replaced.

## Documentation Impact
None. The fast-forward-only pull contract is already stated by the gitreview001 landing in
`docs/22_mcp/mcp_04_05_git.md`; this Issue changes no production behavior and adds no new
statement to document.

## Out of Scope
- The three `git_pull` dry-run and detached-head cases in the same module that
  `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md` row 1 owns.
- The 17 baseline-registered reds that
  `issues/20261211-225748_gittest001_git-guard-test-assertions.md` owns.
- Any change to `scripts/mcp_servers/git/`, `tools/known_test_failures_baseline.txt` entries owned
  by other Issues, or the accepted-remote-form policy.

## Dependencies
- `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md` and its procedure
  `implementations/20261211-131037_1_tests_mcp_servers_git_test_git_security_compliance.py.md`:
  depends on — that procedure edits the same module and owns the dry-run pin at
  `test_git_pull_dry_run_skips_dirty_and_detached_checks`; order its edits and this Issue's edits so
  one landing touches the file.
- `issues/20261211-225748_gittest001_git-guard-test-assertions.md`: unrelated failure group, blocks
  nothing here; both must not be merged into one commit.

## Unresolved Questions
N/A: none.

## AI Implementation Instruction
Edit only this one case. Keep its assertions and the record-shape pins unchanged; do not touch the
three pull cases the gitreview007 procedure owns, do not add a module-level patch, and do not widen
any allowlist or gate. If the module run reports a new failure other than this case, stop and report
it rather than extending the edit.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261211-082427_gitreview005_git-audit-exactly-once.md`
- **Source implementation procedure**: `implementations/done/20261211-111758_05_tests_mcp_servers_git_test_git_security_compliance.py.md`
- **Generated at**: 20261212-135730
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
