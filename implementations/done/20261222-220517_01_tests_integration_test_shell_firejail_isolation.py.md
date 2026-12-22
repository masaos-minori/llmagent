## Goal
Implement `REQ-001` to `REQ-004`: skip the real-run isolation cases when Firejail creates no sandbox.

## Scope
**Release unit**: N/A: not part of a release unit

- Detection, its unit tests, the skip in four cases, and the docstring in one module.

## Assumptions
- Firejail gives a sandboxed child its own mount namespace for any argument set.
- Behavior on an enforcing host and on the WSL2 host is unverified: the planning host has no Firejail binary. The user runs the module on the WSL2 host.
- Production enforcement is unknown and stays an operator check.

## Design decisions
- The signal is the mount namespace link of the child compared with the parent.
- Any probe failure counts as enforced, so the cases run and fail loudly.

## Alternatives considered
- Matching Firejail's warning text: rejected, it depends on wording.
- Checking the kernel name: rejected, it identifies a host, not a behavior.

## Implementation
### Target file
`tests/integration/test_shell_firejail_isolation.py`

### Procedure
1. Add the precondition constant `NOT_ENFORCED` (new) beside `MISSING_BINARY`.
2. Add the helper `_sandbox_enforced` (new) after `_executed_vector`.
3. Call it in the network, DNS, inherited-descriptor, and host-path cases, after the missing-binary check.
4. Add three unit tests and state the signal in the module docstring.

### Method
- `_sandbox_enforced` (new) runs `_executed_vector` with a probe that prints `os.readlink('/proc/self/ns/mnt')`, using `capture_output`, `text`, and `PROBE_TIMEOUT_SEC`. It compares the last stdout line with `os.readlink` of the same path in the parent.
- It returns `False` only when the two links are equal. A non-zero exit, `subprocess.TimeoutExpired`, `OSError`, or a last line that is not a `mnt:[` link returns `True`.
- A skipping case calls `pytest.skip(_reason(<element>, NOT_ENFORCED))`.

### Details
- `NOT_ENFORCED` (new) says that the host Firejail runs the command without creating a sandbox. It carries no path, version, or user value.
- The descriptor case checks before it opens the pipe. The host-path case keeps its contract-name assertions before the checks.
- Unit tests replace `subprocess.run` through `monkeypatch`: the parent link (not enforced), a different link (enforced), and a non-zero exit (enforced).
- Do not change the contract module, its arguments, or any existing assertion.

## Compatibility considerations
- On an enforcing host the four cases run as before.

## Security considerations
- The skip can hide a host that should isolate. The reason text states that no sandbox was created.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/integration/test_shell_firejail_isolation.py -q`: 0 failed. The unit tests pass without Firejail.
- `uv run pytest tests/mcp_servers -q`.
- `uv run ruff format --check tests/integration/test_shell_firejail_isolation.py`, `uv run ruff check tests/integration/test_shell_firejail_isolation.py`, `uv run python tools/check_test_taxonomy.py`.
- On the WSL2 host, the user runs the module: four cases skip with the new reason, 0 failed.

## Completion criteria
- The unit tests cover enforced, not enforced, and failed probe.
- The WSL2 run reports 0 failures, or is recorded as pending for the user.

## Out of Scope
- The shell contract, host configuration, `tests/conftest.py`, and a stronger DNS assertion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change in Implementation > Procedure | Completed | 2026-12-22 | 2026-12-22 | Files: tests/integration/test_shell_firejail_isolation.py |
| 2 | Add the unit tests | Completed | 2026-12-22 | 2026-12-22 | Three parametrized unit cases added |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | 4 passed, 9 skipped; no Firejail on this host, so the WSL2 run is pending for the user |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261222-150122_firejail001_skip-unenforced-firejail.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-214629_firejail001_skip-unenforced-firejail.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-220517
- **Related target files**: `tests/integration/test_shell_firejail_isolation.py`
