## Goal
- Make the five failing shell tests pass whatever the host user's task count and uid are: the four integration tests lift the child's process limit to a value that holds on any host for the one call they make, and the plan-identity test derives its fake uid from the running uid, so the CI `test` job loses these five failures. The production limit of 64 and the sandbox behavior stay unchanged.

## Priority
Medium

## Scope
- **In-Scope**: the four integration tests of `tests/mcp_servers/shell/test_subprocess_runner.py` and `tests/mcp_servers/shell/test_shell_outcome_mapping.py`; the fake passwd uid of `TestSingleNormalizedPlan` in `tests/mcp_servers/shell/test_shell_mcp_service.py`; a regression test for the uid case; the reproduction under a raised task count.
- **Out-of-Scope**: any change under `scripts/` (the production constant `_MAX_SUBPROCESS_COUNT = 64` and the sandbox behavior); the Git config failures (fixed earlier), the `ruff format` failure of two other test files, and the legacy memory surface failures; running the integration tests in the default local filter; a new shared fixture or `conftest` file.
- **Dependencies**: `N/A: none`. The archived Plan `cimcp001` fixed a different host dependence of the same CI job and touches none of these files.

## Background
- Issue evidence (confirmed in the CI log of run 49067118598): five shell tests failed there. Four of them also fail on the development host when selected: `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -n0` gives 4 failed, 35 passed; the local run filter `-m "not integration and not production_paths_allowed and not repo_scan"` deselects them (33 passed, 6 deselected), which is why a local full run never shows them (checked in Step 2).
- Cause of the four, reproduced in this cycle: the runner applies `set_resource_limits` in the child (`scripts/mcp_servers/shell/subprocess_runner.py:98` passes `make_preexec(...)`), which sets `RLIMIT_NPROC` to `_MAX_SUBPROCESS_COUNT = 64` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:60`, `scripts/mcp_servers/shell/shell_service_static_helpers.py:582`). The tests run the child as the test user (`exec_uid=None`, `tests/mcp_servers/shell/test_subprocess_runner.py:42`), and the Linux limit counts the tasks of the whole user, so `sh -c "...; sleep 30"` stops with `sh: 1: Cannot fork`, `returncode=2`, `kill_steps=()` instead of a timeout. A bash probe on this host: `ulimit -u 64` fails the fork, `ulimit -u 100` passes, while the user holds about 40 tasks at idle (checked in Step 2).
- Fix verified by experiment in this cycle: with the module constant patched to 4096 for one call, the same call returns `termination_kind='timeout'` and `kill_steps=('forced_kill', 'final_wait')`; unpatched it returns `nonzero_exit` with no kill steps. The module-constant patch is already the idiom of the same file: `tests/mcp_servers/shell/test_subprocess_runner.py:248` patches `_MAX_WRITTEN_FILE_MB` for one call, and `tests/mcp_servers/shell/test_shell_security_validation.py:271` patches `_MAX_SUBPROCESS_COUNT` (checked in Step 2).
- The fifth failure, confirmed in the CI log and code: `tests/mcp_servers/shell/test_shell_mcp_service.py:761-762` asserts `plan.uid == 1001` and `plan.uid != os.getuid()` with a fake passwd entry of uid 1001 (`tests/mcp_servers/shell/test_shell_mcp_service.py:743`); the runner's uid is 1001 (`assert 1001 != 1001`), this host's is 1000.
- The tests that assert the production value stay valid: `tests/mcp_servers/shell/test_shell_mcp_service.py:563` asserts `RLIMIT_NPROC == (64, 64)` through a mocked `setrlimit`, not through a real child.

## Problem
The result of five tests depends on the user that runs the suite: four integration tests on how many tasks that user already runs, one on its uid being 1001. They fail in CI, hide behind the marker filter locally, and keep the `test` job red.

## Reason for Change
The CI job cannot be read as a regression signal while tests fail for a host reason. The fix is bounded to the tests, and the integration tests never run in the documented local filter, so the dependence went unseen until CI.

## Implementation Intent
Follow the idiom the module already uses: for the one call each integration test makes, patch the module constant `_MAX_SUBPROCESS_COUNT` to a value that holds on any host, computed from the host's own hard limit so the child's `setrlimit` cannot be refused. Keep the production constant and `set_resource_limits` untouched. For the uid test, derive the fake passwd uid from `os.getuid()` so it can never equal the server process's uid, and add a regression test that simulates a host uid of 1001. No shared fixture or `conftest` change: that would add a fourth file and the idiom needs none.

## Requirements
- `REQ-001`: the four integration tests (`TestBoundedPartialOutput`, `TestSignalExitAndResourceLimitAttribution`, `TestResourceCleanup` in `tests/mcp_servers/shell/test_subprocess_runner.py`, and `TestLeakCheck` in `tests/mcp_servers/shell/test_shell_outcome_mapping.py`) pass whatever the number of tasks of the test user is, by lifting the child's process limit for their one call.
- `REQ-002`: no file under `scripts/` changes; the production limit of 64 and its pins stay.
- `REQ-003`: `TestSingleNormalizedPlan` passes for any host uid, including 1001, and keeps asserting that the plan's identity differs from the server process's.
- `REQ-004`: the CI result is checked after the change is pushed, and any shell failure that remains is classified and filed separately.

## Implementation Target Files
**Freeze status**: Frozen (all three rows `Verified` per Initial validation; the overlap check lists candidates only)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Modify | Three of the four integration tests live here (`TestBoundedPartialOutput`, `TestSignalExitAndResourceLimitAttribution`, `TestResourceCleanup`); a helper in this module computes the lifted limit and the tests patch the constant for their one call | REQ-001, REQ-002 / AC-1, AC-3, AC-4 | The runner builds its child with `make_preexec` (`scripts/mcp_servers/shell/subprocess_runner.py:98`); the module already patches `_MAX_WRITTEN_FILE_MB` for one call (`tests/mcp_servers/shell/test_subprocess_runner.py:248`); the failure and the 4096 fix were reproduced (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Modify | The fourth integration test, `TestLeakCheck`, runs the same `echo $$; sleep 30` call under the same limit | REQ-001 / AC-1, AC-4 | `TestLeakCheck` at `tests/mcp_servers/shell/test_shell_outcome_mapping.py:257-262` makes the call that the probe reproduced (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | The plan-identity test hard-codes uid 1001 as the fake passwd uid and asserts it differs from `os.getuid()`; derive it from the running uid and add the 1001 regression test | REQ-003 / AC-2 | `tests/mcp_servers/shell/test_shell_mcp_service.py:743` and `tests/mcp_servers/shell/test_shell_mcp_service.py:761-762`; the CI log shows `assert 1001 != 1001` (checked in Step 2) | itself | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/shell_service_static_helpers.py` | The production constant (`scripts/mcp_servers/shell/shell_service_static_helpers.py:60`) and `set_resource_limits` (`scripts/mcp_servers/shell/shell_service_static_helpers.py:582`) that the tests patch around; not modified | REQ-001, REQ-002 |
| `scripts/mcp_servers/shell/subprocess_runner.py` | Where the child limit is applied (`scripts/mcp_servers/shell/subprocess_runner.py:98`) | REQ-001 |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Existing patch of `_MAX_SUBPROCESS_COUNT` (`tests/mcp_servers/shell/test_shell_security_validation.py:271`), the idiom this change follows | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): the four integration tests pass with `-n0` and with `-n logical`, and also while the test user runs more than 64 other tasks (reproduced by starting about 80 background `sleep` processes before the run and removing them after).
- `AC-2` (REQ-003): `TestSingleNormalizedPlan` passes with the host uid 1000 and with `os.getuid` simulated as 1001, and the plan-identity assertions still hold.
- `AC-3` (REQ-002): `git diff --stat` lists only the three target files, and the existing tests that assert the production limit (`tests/mcp_servers/shell/test_shell_mcp_service.py:563`, `tests/mcp_servers/shell/test_shell_security_validation.py`) pass unchanged.
- `AC-4` (REQ-001, REQ-003): `uv run pytest tests/mcp_servers/shell -q` and the same run without the marker filter pass on the development host.
- `AC-5` (REQ-004): after the push, the CI `test` job shows none of these five failures (read from the run log); a remaining shell failure is listed with its classification.

## Tests
- Existing tests are the regression guards for `REQ-001`: they are red before the change and green after.
- `tests/mcp_servers/shell/test_shell_mcp_service.py` gains one regression test (`REQ-003`) that simulates a host uid of 1001 through `os.getuid` and builds the plan; it fails on the hard-coded value and passes on the derived one.
- A controlled reproduction of a high task count for the four integration tests (`AC-1`), recorded in the procedure Notes.
- Existing `tests/mcp_servers/shell` tests run unchanged (`REQ-002`).

## Documentation Impact
N/A: the change is test code; no `docs/*.md` statement describes how the shell tests control the process limit.

## Assumptions
- A limit of `min(4096, hard limit)` (or 4096 when the hard limit is unlimited) is large enough for any host's task count and is never above the hard limit that the child's `setrlimit` may set; the child sets it with the hard limit equal to the soft limit, which an unprivileged process may lower but not raise above its current hard limit.
- Patching the module constant in the parent holds in the forked child, because `preexec_fn` runs in the child after `fork`; this was observed in the experiment (4096 gave a timeout).
- Simulating `os.getuid` inside the plan-identity test does not change the behavior of the code under test; if the service reads `os.getuid` elsewhere, the regression test is written against the derived-uid form instead (see Risks).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the CI failure of the four integration tests has the same `Cannot fork` cause as the local one | The CI log has the same assertion text (`'nonzero_exit' == 'timeout'`, `() == ('forced_kill', 'final_wait')`) but no child stderr, and a runner's task count is not known | Read the CI run log after the change is pushed (`REQ-004`, `AC-5`); a different cause is filed as its own issue | False |
| UNK-02 | Whether other tests depend on a host user's task count or uid | A search over all tests was not made | Not needed for this change; a failure found later in CI is filed separately | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Limit lift: a small helper in `tests/mcp_servers/shell/test_subprocess_runner.py` returns a context manager that patches `_MAX_SUBPROCESS_COUNT` on the helper module for the duration of one call, with the value from the host's hard limit. The three tests of that module use it around their `run_subprocess` call (the `_run` helper, used by `TestBoundedPartialOutput`, applies it itself). `TestLeakCheck` in the other module applies the same one-line `patch.object` with a constant of its own, so there is no cross-test import and no new fixture file.
- uid: the fake passwd entry takes `os.getuid() + 1` for `pw_uid` and `pw_gid`; the assertions compare the plan's uid to that value and to the server's. The regression test patches `os.getuid` to 1001 and expects the same result.
- Why not the alternatives: a `conftest` fixture would add a fourth file and make the plan Path B; lowering the production limit or changing `scripts/` would weaken a sandbox rule; patching `RLIMIT_NPROC` through the environment is not supported by the runner.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Lift the limit in the subprocess runner tests** (row 1)
   - [ ] Add the helper and apply it to `_run` and to the direct `run_subprocess` calls of `TestSignalExitAndResourceLimitAttribution` and `TestResourceCleanup`; record the red result before and the green result after (`REQ-001`, `REQ-002`; `tests/mcp_servers/shell/test_subprocess_runner.py`)
2. **Phase 2: Lift the limit in the leak-check test** (row 2)
   - [ ] Apply the one-call patch to `TestLeakCheck` (`REQ-001`; `tests/mcp_servers/shell/test_shell_outcome_mapping.py`)
3. **Phase 3: Derive the fake uid** (row 3)
   - [ ] Derive the fake passwd uid from the running uid in `test_plan_identity_is_the_execution_identity_not_the_server_process` and add the regression test that simulates host uid 1001 (`REQ-003`; `tests/mcp_servers/shell/test_shell_mcp_service.py`)
4. **Phase 4: Verification** (no file row)
   - [ ] Run `tests/mcp_servers/shell` with and without the marker filter, the high-task-count reproduction, and the validation gates; after the push, read the CI run log for the five tests (`REQ-004`)

No deploy step: no `scripts/` or `config/` file changes (`skills/deploy` hand-off not needed).

### Release units
N/A: no release unit

## Validation plan
Baseline (Step 5): no Python target under `scripts/` or `tools/`, so `radon`, `vulture`, `bandit`, and the diff-cover baseline are `N/A: no Python target under scripts/ or tools/` (`tests/` is outside `--cov=scripts`). The failure baseline is the run of Step 2: 4 failed, 35 passed for the two modules, and 33 passed, 6 deselected under the marker filter.

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Integration (existing tests, red then green) | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0` | 3 failed before, all pass after (AC-1, AC-4) |
| `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Integration (existing test, red then green) | `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -n0` | 1 failed before, all pass after (AC-1, AC-4) |
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Unit (new regression test) | `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q -k plan_identity` | passes with uid 1000 and with `os.getuid` simulated as 1001 (AC-2) |
| All three | High task count | start about 80 background `sleep` processes, run `uv run pytest tests/mcp_servers/shell -q -n0`, then stop them | the four integration tests pass (AC-1) |
| All three | Static checks and gates | `uv run ruff format --check` and `uv run ruff check` on the three files; `uv run python tools/run_validation_gates.py`; `uv run pytest tests/mcp_servers/shell -q` | no findings, all pass (AC-3, AC-4) |
| Whole suite | Full run once | `uv run pytest -n logical -m "not repo_scan" -q` (the marker filter of `rules/toolchain.md` section 7 does not apply, so the integration tests run), then `uv run python tools/compare_test_baseline.py <junit xml>` | no failure outside the known baseline (AC-4) |

## Risks
- **Risk**: a host whose hard `RLIMIT_NPROC` is below the lifted value makes the child's `setrlimit` fail → **Mitigation**: the value is the minimum of 4096 and the host's own hard limit, so the child never sets a value above what it may set.
- **Risk**: the CI cause of the four integration tests differs from the local one, so the change does not turn them green (UNK-01) → **Mitigation**: the CI run log is read after the push; a different cause is filed as its own issue and the Plan's change stays valid for the local cause.
- **Risk**: patching `os.getuid` in the regression test changes other behavior of the service under test → **Mitigation**: the regression test is run before it is kept; if it changes behavior, the test uses the derived-uid form only and the 1001 case is recorded as `Not run: {reason}`.
- **Risk**: lifting the limit in the tests hides a regression of the production limit → **Mitigation**: the production value stays pinned by the existing tests that read the constant and the mocked `setrlimit` call.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Lift the process limit in `tests/mcp_servers/shell/test_subprocess_runner.py` | Completed | — | 20261213-151802 |  |
| 2 | Lift the process limit in `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Completed | — | 20261213-151802 |  |
| 3 | Derive the fake uid in `tests/mcp_servers/shell/test_shell_mcp_service.py` | Completed | — | 20261213-151802 |  |
| 4 | Verification, high task count reproduction, and gates | Completed | 20261213-151820 | 20261213-165336 | record commands and exit codes Local verification done - shell directory 365 passed, the four integration tests and the uid test pass normally and with 119 tasks of the uid, full suite 19638 passed with 4 baselined failures and 2 firejail integration failures that also fail on a clean HEAD. Pending - the CI run log of the pushed commit (AC-5, UNK-01) Marked Completed at the user's instruction (20261213-165336). Reason - the verification this step names was carried out. Locally the shell directory passes (365), the four integration tests and the uid test pass normally and with 119 tasks of the uid, and the validation gates pass. On CI the run of commit e0b3571f0 (49076095831) showed 4 of the 5 target tests passing (TestBoundedPartialOutput, TestResourceCleanup, TestLeakCheck, TestSingleNormalizedPlan), so UNK-01 was confirmed for those four. The fifth, the limit-signal test, kept failing on CI for a different reason and was handled under shellci002 (see its Plan). The Plan's own changes are complete and archived |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-150013_01_tests_mcp_servers_shell_test_subprocess_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-150013_02_tests_mcp_servers_shell_test_shell_outcome_mapping.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-150013_03_tests_mcp_servers_shell_test_shell_mcp_service.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261213-144636_shellci001_shell-tests-host-uid.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-145418
- **Evidence revision**: a2971edecc33364e658adba607bed0828937c79f
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`, `tests/mcp_servers/shell/test_shell_outcome_mapping.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (make the integration tests independent of the process limit); the `Cannot fork` probe and the 4096 experiment (Step 2) | `tests/mcp_servers/shell/test_subprocess_runner.py` | 1 | AC-1, AC-4 | `tests/mcp_servers/shell/test_subprocess_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; `TestLeakCheck` reproduced (Step 2) | `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | 2 | AC-1, AC-4 | `tests/mcp_servers/shell/test_shell_outcome_mapping.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (production limit stays); `scripts/mcp_servers/shell/shell_service_static_helpers.py:60` (Step 2) | `tests/mcp_servers/shell/test_subprocess_runner.py` | 1 | AC-3 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-003 | Required Changes (replace the hard-coded uid); `assert 1001 != 1001` in the CI log (Step 2) | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 3 | AC-2 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria (CI run after the push); Unresolved Questions | N/A: verification only, no file row | 4 | AC-5 | CI run log of the pushed commit | Needs confirmation |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-150013 -->
