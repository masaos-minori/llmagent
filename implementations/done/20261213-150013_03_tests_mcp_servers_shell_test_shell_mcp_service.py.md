## Goal
Make the plan-identity test of `tests/mcp_servers/shell/test_shell_mcp_service.py` pass for any host uid: derive the fake passwd uid from the running uid instead of hard-coding 1001, and cover a host uid of 1001 and 0 as cases of the same test (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/shell/test_shell_mcp_service.py` only (the test `test_plan_identity_is_the_execution_identity_not_the_server_process` of `TestSingleNormalizedPlan`). Source: the frozen Plan `plans/20261213-145418_shellci001_shell-tests-host-uid.md`.
- No file under `scripts/` changes.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and `tools/compute_plan_dependency_order.py` reports it ready. `tools/check_evidence_freshness.py check` exited 0, so the Plan's claims were not re-verified in full; the test body was read again in this cycle: it builds a fake passwd entry with `pw_uid=1001` and `pw_gid=1001`, patches `pwd.getpwnam`, builds a plan, and asserts `plan.uid == 1001` and `plan.uid != os.getuid()`.
- Overlap judgment: `tools/check_plan_target_overlaps.py` lists no overlap that names this Plan.
- The CI log shows `assert 1001 != 1001`: the runner's uid is 1001. This host's uid is 1000, so the test passes here.
- A search of `scripts/mcp_servers/shell/` finds no call to `os.getuid`, so simulating the host uid by patching `os.getuid` in the test does not change the code under test. If a later change makes the service read it, the simulated cases fail and the derived-uid form alone stays.
- The Plan's Tests section names a regression test; it is implemented as parametrized cases of this test, which gives the same coverage with one body.

## Design decisions
- The fake uid and gid are `os.getuid() + 1`, read after the optional simulation, so the fake identity can never equal the server process's.
- The test is parametrized over the simulated host uid: the real one (no patch), 0, and 1001. The 1001 case is the regression for the CI failure.

## Alternatives considered
N/A: the Plan's Design section fixes the approach.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`

### Procedure
1. Re-read the test and the imports before editing.
2. Parametrize `test_plan_identity_is_the_execution_identity_not_the_server_process` with a `host_uid` (new) argument whose values are the real uid (use `None` for "do not patch"), 0, and 1001, and add `host_uid` (new) to its signature.
3. When `host_uid` (new) is not `None`, patch `os.getuid` with `monkeypatch` to return it, before the fake entry is built.
4. Compute the fake uid as `os.getuid() + 1`, use it for `pw_uid` and `pw_gid`, and change the assertions to `plan.uid == fake_uid` and `plan.uid != os.getuid()`.
5. Update the comment so it says the fake identity is derived from the running uid.
6. Record the failing result of the 1001 case before the change (run it with the old assertions by simulating `os.getuid` as 1001) and the passing result after in the Notes of row 1.

### Method
One parametrization and a derived value; the identity assertions keep their meaning.

### Details
- Keep the `SimpleNamespace` entry fields other than the uid and gid as they are.
- With the simulated uid 1001 the fake uid is 1002, so `plan.uid != os.getuid()` holds; with the old hard-coded value it fails, which is the red evidence.
- `pytest.MonkeyPatch` is already used in the module; no new import is needed beyond what the parametrization requires.

## Compatibility considerations
N/A: test code only.

## Security considerations
N/A: no secret or network access; the test builds a plan from a fake passwd entry and spawns nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q -k plan_identity`: passes for the three cases.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`: the module passes, including the test that asserts the production `RLIMIT_NPROC` value through a mocked `setrlimit`.
- `uv run ruff format --check` and `uv run ruff check` on the file.
- `uv run python tools/run_validation_gates.py` (fast mode): passes for the changed file.

## Completion criteria
- The test passes for the real uid, 0, and 1001, and still asserts that the plan's identity differs from the server process's.
- The module's other tests are unchanged and pass.

## Out of Scope
- `tests/mcp_servers/shell/test_subprocess_runner.py` (seq 01) and `tests/mcp_servers/shell/test_shell_outcome_mapping.py` (seq 02).
- Any change under `scripts/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Derive the fake uid from the running uid, parametrize the host uid, and record the red and green results | Completed | 20261213-150924 | 20261213-151054 | Step 2 clean (structure, stale); plan batch member 3 of 3 Files: tests/mcp_servers/shell/test_shell_mcp_service.py (test_plan_identity_is_the_execution_identity_not_the_server_process parametrized over host_uid None, 0, 1001; the fake uid is os.getuid() + 1). Red before: with the fake uid still 1001 the host_uid=1001 case failed, 2 passed. Green after: 3 passed. The simulation patches os.getuid inside the test body, after tmp_path exists, because a session-wide patch breaks the tmp_path ownership check |
| 2 | Run the module tests, the static checks, and gates per Validation plan | Completed | 20261213-151753 | 20261213-151753 | ruff, gates pass; module passes (59) and the shell directory passes (365); stays In Progress until the end-of-batch full suite; Full suite at batch end (marker filter lifted, only repo_scan deselected) - 19638 passed, 10 skipped, 6 failed: 4 baselined (legacy memory surface inventory) and 2 in tests/integration/test_shell_firejail_isolation.py that also fail on a clean HEAD worktree (firejail behaviour of this host, independent of this batch). The shell directory passes 365. diff-cover is N/A: only tests/ changed. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261213-144636_shellci001_shell-tests-host-uid.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-145418_shellci001_shell-tests-host-uid.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-150013
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`
