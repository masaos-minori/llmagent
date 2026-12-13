## Goal

Remove the undeclared `dry_run` argument from the three `git_pull` live-call tests, so each call is a
call the registered `GitPullRequest` accepts, and keep each test pinned at the denial code the stage
that produced it reports (REQ-006, AC-4).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 1-5 and 14 land as one commit (the Plan's commit grouping, not a declared release unit).

- Three argument dictionaries in three existing tests; no assertion is weakened and no new test is
  added by this document.

## Assumptions

- `GitPullRequest` (`scripts/mcp_servers/git/git_models.py:347-350`) declares `remote`, `branch`, and
  no `dry_run`, and `RepoPathMixin` sets `extra="forbid"` (`scripts/mcp_servers/git/git_models.py:246-256`),
  so `dry_run` on `git_pull` is an invalid call, not a feature request (Plan Assumptions).
- `git_pull` keeps `preview_capability: "none"` (`scripts/mcp_servers/git/git_tools.py:190`), so the
  pull path never had a preview value to read: removing the argument removes nothing the tests
  exercised.
- The code tokens the tests read come from `reported_codes()`
  (`tests/mcp_servers/git/test_git_security_compliance.py:100-111`), which scans whole tokens against
  the registered Git code set.

## Design decisions

- Correct the call, not the model: the fix is deleting the undeclared key rather than adding a
  `dry_run` field to `GitPullRequest` (Plan Implementation Intent).
- Keep every original denial assertion in place, so the Stage-5 pipeline denial coverage the tests
  were written for is not replaced by a boundary rejection (Plan Risks mitigation).

## Alternatives considered

- Leaving the argument in place: rejected, the calls would then assert against a boundary rejection,
  and `test_pull_non_protected_branch_allowed` would pass vacuously because a validation rejection
  also satisfies "no `protected_branch_denied`".
- Adding a `dry_run` field to `GitPullRequest`: rejected, that would give `git_pull` a preview
  capability the tool metadata says it does not have.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`

### Procedure

- `TestLiveCallToolAuthorization::test_pull_protected_branch_denied` (`:1862`, argument block at
  `:1892`): delete the `"dry_run": False` entry from the `git_pull` args and keep
  `reported_codes(...) == {"protected_branch_denied"}`.
- `test_pull_non_protected_branch_allowed` (`:1911`, argument block at `:1939`): delete the
  `"dry_run": False` entry and keep the assertion that `protected_branch_denied` is absent, which now
  reads a call that reaches the availability, path-resolution, and dispatch stages instead of being
  refused at the boundary.
- `test_pull_implicit_target_denied` (`:2096`, argument block at `:2124`): delete the
  `"dry_run": False` entry and keep `codes == {"validation_error"}`; `GitPullRequest` accepts
  `branch: ""` (no length bound at `scripts/mcp_servers/git/git_models.py:350`), so the code keeps
  coming from the empty-branch rejection in the ref-validation stage
  (`scripts/mcp_servers/git/git_ref_validation.py:125`) that produces it today.

### Method

- Delete one dictionary entry per test; do not touch the fixtures, the config save/restore blocks, or
  the assertions.
- Run the module with the row 1 registration in place before committing: the two denial-code tests
  are the measured failures (2 of 581 in the probe) and this row is what turns them green.

### Details

- `test_git_pull_rejects_undeclared_dry_run_argument_at_the_model_boundary` (`:596`) already pins the
  model boundary and is not changed: it is where an undeclared `dry_run` on `git_pull` is supposed to
  be asserted today.
- `test_push_dry_run_skips_dirty_precondition_pull_does_not` (`:2542`) already sends `dry_run` only
  on `git_push` (which declares the field) and sends `git_pull` without it, so it stays green through
  the whole change.
- The re-probe at HEAD (ten registrations injected by a pytest plugin, no repository file modified)
  found exactly these two Git failures and no other: `tests/mcp_servers/web_search/` stayed green
  (397 tests), and the third failure was in `tests/mcp_servers/test_mcp_tool_validators.py` (row 14).

## Compatibility considerations

- These tests are the Stage-5 denial coverage for the write protection pipeline
  (`docs/22_mcp/mcp_04_05_git.md`); keeping each original code assertion is what keeps that coverage
  attributed to the pipeline rather than to the boundary.
- The three tests use the class-local `client` fixture of `TestLiveCallToolAuthorization` (`:1619`), a
  plain `TestClient` over `mcp_servers.git.git_server`; `git_server.py:73` imports `TOOL_LIST` from
  `git_tools.py`, so import-time registration is in effect for that fixture and no fixture changes are
  needed.

## Security considerations

- N/A: test-only. The change removes an invalid call shape from the test corpus instead of widening
  what the server accepts.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/git -n logical -m "not repo_scan"` ordered and shuffled: the two
  measured failures are green and no other Git test changes outcome (AC-4).
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q -p no:randomly` before and
  after, to confirm the denial codes are the same values, not merely present.

## Completion criteria

- No `git_pull` live-call test sends an argument the model does not declare, and each of the three
  tests still asserts its original denial code (`protected_branch_denied`, absent
  `protected_branch_denied`, `validation_error`).

## Out of Scope

- The registration (row 1), the rejection text (row 2), and the new rejection-shape module (row 4,
  covered by the row 1 document as its companion).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `"dry_run"` entry from the three `git_pull` argument blocks | Completed | 20261213-233447 | 20261213-233447 | Files: `tests/mcp_servers/git/test_git_security_compliance.py`. Removed the `dry_run` entry from the three `git_pull` argument blocks and rewrote the stale module docstring that claimed `dry_run` was accepted on `git_pull` (Step 3b finding, the claim does not hold under `extra=forbid`). Fixtures, config save and restore blocks, and the assertions were not touched. |
| 2 | Add or update tests per Validation plan | N/A | — | — | this row is the test change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | Module ran green with the row 1 registration in place (18 passed, in the default random order and with `-p no:randomly`). Gates green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | docs are rows 10-13 |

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
- **Requirement ID**: `REQ-006` (every currently green test stays green; a test that relied on ignored arguments is corrected), `AC-4`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
