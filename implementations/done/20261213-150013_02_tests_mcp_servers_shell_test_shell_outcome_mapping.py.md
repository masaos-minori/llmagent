## Goal
Make `TestLeakCheck` in `tests/mcp_servers/shell/test_shell_outcome_mapping.py` independent of how many tasks the test user already runs, by lifting the child's process limit for its one call (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/shell/test_shell_outcome_mapping.py` only. Source: the frozen Plan `plans/20261213-145418_shellci001_shell-tests-host-uid.md`.
- No file under `scripts/` changes; the production constant stays.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and `tools/compute_plan_dependency_order.py` reports it ready. `tools/check_evidence_freshness.py check` exited 0, so the Plan's claims were not re-verified in full; the range this document edits (`_make_runner`, `TestLeakCheck`) was read again in this cycle and matches the Plan.
- Overlap judgment: `tools/check_plan_target_overlaps.py` lists no overlap that names this Plan.
- The test makes the same `echo $$; sleep 30` call that the probe of the Plan reproduced: it stops with `Cannot fork` under the 64-task limit and returns `timeout` when the constant is patched to a large value for the call.
- The seq order follows the frozen table; the helper of seq 01 lives in another module, so this module defines its own small copy (the Plan's Design section: no cross-test import and no new fixture file).

## Design decisions
- The same rule as seq 01: patch `_MAX_SUBPROCESS_COUNT` on the helper module for the one call, with the smaller of 4096 and the host's hard `RLIMIT_NPROC` (4096 when unlimited).
- The patch is one `with` block around the call, so the later leak assertions run under the normal value.

## Alternatives considered
N/A: the Plan's Design section fixes the approach.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_outcome_mapping.py`

### Procedure
1. Re-read the imports and `TestLeakCheck` before editing.
2. Add `import resource` and the imports the patch needs (`from unittest.mock import patch` and `from mcp_servers.shell import shell_service_static_helpers`) in the module's existing import order.
3. Add a helper `_lifted_task_limit` (new) with the same rule as seq 01 and a module constant for the lifted value (4096).
4. In `test_no_process_pipe_or_task_remains_after_one_call`, wrap the `runner.run_subprocess(...)` call in `with _lifted_task_limit():`; keep the file-descriptor count taken before the call outside it.
5. Record the failing result before and the passing result after in the Notes of row 1 (`uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -n0`).

### Method
A module-level helper and one `with` block; no assertion changes.

### Details
- The test asserts `spawned`, a `timeout` kind, no surviving process, and an unchanged descriptor count; none depends on the limit's value, only on the child being able to fork.
- The patch must not enclose the descriptor counts, so they measure the call, not the patch.

## Compatibility considerations
N/A: test code only; the production limit and its pins are unchanged.

## Security considerations
N/A: no secret or network access; the child runs as the test user as before.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_outcome_mapping.py -q -n0`: one failure before, all pass after; also with `-n logical`.
- With about 80 background `sleep` processes started first (and removed after), the run passes.
- `uv run ruff format --check` and `uv run ruff check` on the file.
- `uv run python tools/run_validation_gates.py` (fast mode): passes for the changed file.

## Completion criteria
- `TestLeakCheck` passes whatever the user's task count is, and no assertion of the module is weakened.
- The red and green results are recorded in the Notes.

## Out of Scope
- `tests/mcp_servers/shell/test_subprocess_runner.py` (seq 01) and `tests/mcp_servers/shell/test_shell_mcp_service.py` (seq 03).
- Any change under `scripts/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and lift the process limit for `TestLeakCheck`; record the red and green results | Completed | 20261213-150841 | 20261213-150924 | Step 2 clean (structure, stale); plan batch member 2 of 3 Files: tests/mcp_servers/shell/test_shell_outcome_mapping.py (imports resource, AbstractContextManager, patch, shell_service_static_helpers; _LIFTED_TASK_LIMIT and _lifted_task_limit; the lift around the run_subprocess call of TestLeakCheck). Red before: 1 failed 19 passed with -n0. Green after: 20 passed with -n0 and -n logical, and 20 passed with 119 tasks of the uid |
| 2 | Run the module tests (also under a high task count), the static checks, and gates per Validation plan | Completed | 20261213-151753 | 20261213-151753 | ruff, gates pass; module passes normally and under a high task count; stays In Progress until the end-of-batch full suite; Full suite at batch end (marker filter lifted, only repo_scan deselected) - 19638 passed, 10 skipped, 6 failed: 4 baselined (legacy memory surface inventory) and 2 in tests/integration/test_shell_firejail_isolation.py that also fail on a clean HEAD worktree (firejail behaviour of this host, independent of this batch). The shell directory passes 365. diff-cover is N/A: only tests/ changed. |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261213-144636_shellci001_shell-tests-host-uid.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-145418_shellci001_shell-tests-host-uid.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-150013
- **Related target files**: `tests/mcp_servers/shell/test_shell_outcome_mapping.py`
