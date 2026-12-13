## Goal
Make the three integration tests of `tests/mcp_servers/shell/test_subprocess_runner.py` that start a real child process independent of how many tasks the test user already runs, by lifting the child's process limit for the one call each test makes (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/shell/test_subprocess_runner.py` only. Source: the frozen Plan `plans/20261213-145418_shellci001_shell-tests-host-uid.md`.
- No file under `scripts/` changes; the production constant `_MAX_SUBPROCESS_COUNT = 64` stays.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and `tools/compute_plan_dependency_order.py` reports it ready. `tools/check_evidence_freshness.py check` exited 0 (16 unchanged, 0 changed), so the Plan's claims were not re-verified in full; the ranges this document edits (`_make_runner`, `_run`, `TestBoundedPartialOutput`, `TestSignalExitAndResourceLimitAttribution`, `TestResourceCleanup`) were read again in this cycle and match the Plan.
- A correction was made to the Plan in this cycle: the `Related Tests` cell of each of its three target rows named the row's own file, which `tools/check_plan_target_rows.py` counts as a companion of itself (0 documents to generate); it now reads `itself`, the tool's own convention, and the tool reports 3 documents.
- Overlap judgment: `tools/check_plan_target_overlaps.py` lists no overlap that names this Plan.
- Cause and fix, reproduced in plan-to-implementation-procedure Step 3a: the child runs as the test user (`exec_uid=None`), the runner applies `_MAX_SUBPROCESS_COUNT = 64` as `RLIMIT_NPROC`, and the limit counts every task of the user, so the child stops with `sh: 1: Cannot fork`. With the module constant patched to 4096 for one call the same call returns `timeout` with `('forced_kill', 'final_wait')`.
- Patching the constant in the parent holds in the forked child, because the limit is applied by `preexec_fn` after the fork; the module already relies on this for `_MAX_WRITTEN_FILE_MB`.

## Design decisions
- One helper in this module returns the patch context for the constant, so the three tests share one definition of "a value that holds on any host": the smaller of 4096 and the host's hard `RLIMIT_NPROC`, or 4096 when the hard limit is unlimited.
- The helper follows the module's existing idiom (`patch.object(shell_service_static_helpers, ...)`); it adds no fixture and no `conftest`.

## Alternatives considered
N/A: the Plan's Design section records why a fixture, a `scripts/` change, or an environment switch is not used.

## Implementation
### Target file
`tests/mcp_servers/shell/test_subprocess_runner.py`

### Procedure
1. Re-read the module's imports, `_make_runner`, and `_run` before editing.
2. Add `import resource` to the imports and a module constant for the lifted value (4096) next to the other module-level definitions.
3. Add a helper `_lifted_task_limit` (new) that reads the hard `RLIMIT_NPROC`, picks the value described under Design decisions, and returns `patch.object(shell_service_static_helpers, "_MAX_SUBPROCESS_COUNT", value)`.
4. In `_run`, wrap the `run_subprocess` call in `with _lifted_task_limit():`; this covers `TestBoundedPartialOutput` and every other test that goes through `_run`.
5. In `test_the_limit_signal_the_runner_applies_is_recorded_as_the_limit_kind`, change the child command to `exec dd ...`, so the shell replaces itself with `dd` and needs no fork. Corrected in code-implementation Step 3b: with the limit lifted the call still returned `nonzero_exit` with `returncode=153` (128 + SIGXFSZ), because the shell forks `dd` and reports its death as an exit status; `exec` makes the signal kill the runner's own child on every shell, and then the lift is not needed for this test (verified: it passes with `exec` alone), so no helper is added there.
6. In `test_no_process_task_or_reader_survives_the_timeout_call`, wrap the `run_subprocess` call in `with _lifted_task_limit():`.
7. Record the failing result before step 4 and the passing result after step 6 in the Notes of row 1 (`uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0`).

### Method
A module-level helper and three `with` blocks; no test body assertion changes.

### Details
- Keep every assertion of the three tests as it is: they prove bounded partial output, limit attribution, and resource cleanup, which the lifted limit does not touch.
- The patch is held only around the call, not around the later assertions, so no other code runs under the lifted value.
- Tests that mock `setrlimit` or read the constant keep seeing 64 outside the `with` block.

## Compatibility considerations
N/A: test code only; the production limit and its pins are unchanged.

## Security considerations
N/A: no secret or network access; the test child runs as the test user as before.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0`: three failures before, all pass after; also with `-n logical`.
- With about 80 background `sleep` processes started first (and removed after), the same run passes.
- `uv run ruff format --check` and `uv run ruff check` on the file.
- `uv run python tools/run_validation_gates.py` (fast mode): passes for the changed file.

## Completion criteria
- The three tests pass whatever the user's task count is, the production constant is unchanged, and no assertion of the module is weakened.
- The red and green results are recorded in the Notes.

## Out of Scope
- `tests/mcp_servers/shell/test_shell_outcome_mapping.py` (seq 02) and `tests/mcp_servers/shell/test_shell_mcp_service.py` (seq 03).
- Any change under `scripts/` and the Git config tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and lift the process limit for the three tests; record the red and green results | Completed | 20261213-150344 | 20261213-150830 | Step 2 clean (structure, stale); plan batch member 1 of 3 Files: tests/mcp_servers/shell/test_subprocess_runner.py (import resource and AbstractContextManager; _LIFTED_TASK_LIMIT and _lifted_task_limit; the lift in _run and in the resource-cleanup test; exec dd in the limit-signal test). Red before: 3 failed 16 passed with -n0. Green after: 19 passed with -n0 and -n logical, and 19 passed with 119 tasks of the uid (80 background sleeps). Step 3b correction - the limit-signal test also depended on the shell forking dd (returncode 153), fixed with exec dd, no lift needed there |
| 2 | Run the module tests (also under a high task count), the static checks, and gates per Validation plan | Completed | 20261213-151753 | 20261213-151753 | ruff format and check, gates pass; module tests pass normally and under a high task count; stays In Progress until the end-of-batch full suite; Full suite at batch end (marker filter lifted, only repo_scan deselected) - 19638 passed, 10 skipped, 6 failed: 4 baselined (legacy memory surface inventory) and 2 in tests/integration/test_shell_firejail_isolation.py that also fail on a clean HEAD worktree (firejail behaviour of this host, independent of this batch). The shell directory passes 365. diff-cover is N/A: only tests/ changed. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261213-144636_shellci001_shell-tests-host-uid.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-145418_shellci001_shell-tests-host-uid.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-150013
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`
