# Make the two firejail integration tests skip, or pass, on a host where the sandbox mechanism does not work

## Priority
Medium

## Summary
Two tests of `tests/integration/test_shell_firejail_isolation.py` fail on the development host (WSL2) although firejail is installed, and they also fail on a clean checkout of `HEAD`, so they are host-specific, not a regression. They carry the `integration` marker, so the documented local run never shows them. Find the cause and make them skip with a stated reason (the file's own convention) when the mechanism is not confirmed on the host, or fix them if the cause is a test defect. The outcome is that an integration-inclusive run on this host has no host-specific failure.

## Background
- Evidence (confirmed, local run of the integration marker only, 2026-12-13): `uv run pytest -m integration tests/ -n logical` reports 2 failed, 99 passed, 9 skipped in about 106 s. The failures are `test_inherited_file_descriptor_state_as_the_contract_states` (`tests/integration/test_shell_firejail_isolation.py:154`), which ends with `subprocess.TimeoutExpired` for `firejail --private --net=none --noroot -- python3 -c ...`, and `test_isolated_host_paths_are_blacklisted_as_unreadable_placeholders` (`tests/integration/test_shell_firejail_isolation.py:214`), which asserts `'not_placeholder_unreadable' == 'placeholder_unreadable'`.
- Evidence (confirmed, local run on a clean worktree of the pushed `HEAD` `ec38b5d89`): the same two tests fail there too (2 failed, 3 passed, 5 skipped for the file), so no change of the session caused them.
- Environment (confirmed): firejail 0.9.74 on kernel `6.6.87.2-microsoft-standard-WSL2`.
- The file already skips tests whose mechanism is not available, with a reason built by `_reason(...)` from named causes such as a missing binary or an unconfirmed mechanism (`tests/integration/test_shell_firejail_isolation.py:133-237`); the whole module is marked `integration` and `contract` (`tests/integration/test_shell_firejail_isolation.py:28`). These two tests have no such host condition.
- The CI runs every test, including the integration marker (`.github/workflows/ci.yml:95`); in the two CI runs examined (49076095831 and 49082642650) neither test appears among the failures. Whether they pass or are skipped there is 不明.

## Problem
On a host where firejail is present but its sandbox does not work as the tests assume (here, a WSL2 kernel), the two tests fail instead of skipping, so a run that includes the integration marker reports host-specific failures that cannot be told from a regression without a clean-checkout comparison.

## Reason for Change
The failures block any local run that includes the integration tests (see the CI-parity issue of this batch, which depends on this one) and each of them costs a manual comparison against a clean checkout to be explained.

## Implementation Intent
First find why the two probes behave differently here: a firejail feature that WSL2 does not provide (the probe times out, or the blacklisted paths are readable), or a test assumption. Then, if the cause is the host mechanism, skip the two tests when a cheap probe shows the mechanism is not confirmed, with a reason in the file's existing `_reason` convention, as the other tests of the file do. If the cause is a test defect, fix the test. Do not weaken an assertion for a host where the mechanism works.

## Target Files or Areas
- `tests/integration/test_shell_firejail_isolation.py`
- `scripts/mcp_servers/shell/shell_sandbox_contract.py` (read: the contract the tests state; a change here is not expected)

## Required Changes
- Reproduce each failure and record the observed state (the timed-out command and its output, and the observed blacklist state).
- State the cause with evidence for each test.
- Make each test skip with a reason when the mechanism is not confirmed on the host, or fix it, according to the cause.
- Confirm in a CI run that the tests still pass (or skip with the same reason) there.

## Constraints
- A test must still fail when the mechanism works and the isolation is broken; the skip condition is a probe of the mechanism, not a host-name check.
- No change under `scripts/` unless the cause is shown to be a defect of the sandbox contract, which is then reported instead of changed.

## Acceptance Criteria
- `uv run pytest -m integration tests/integration/test_shell_firejail_isolation.py -q` on the development host reports no failure (skips carry a reason).
- On a host where the mechanism works, the tests still assert the contract unchanged.
- The cause of each failure is stated in the change record.
- The CI `test` job shows no new failure from this file.

## Testing Expectations
- The test file itself, on the development host and in CI.
- `uv run ruff format --check`, `uv run ruff check` on the changed file, and `uv run python tools/run_validation_gates.py`.
- If a probe helper is added, a test of the probe that uses a stand-in for the firejail call.

## Documentation Impact
Documentation update is not expected. If the cause shows that a documented sandbox guarantee is not available under WSL2, record the boundary in the Shell MCP document that owns the sandbox contract.

## Out of Scope
- Running the integration marker in the default local run (the CI-parity issue of this batch).
- The other integration tests of the repository and the shell tests fixed under `shellci001` and `shellci002`.
- Changing the sandbox contract or the firejail profile.

## Dependencies
N/A: none. The sibling check found no open issue or in-flight plan that targets this test file; many open issues name `tools/run_validation_gates.py` only as a validation command.

## Unresolved Questions
- 不明: the cause of each failure (a firejail feature that WSL2 lacks, a timing assumption, or a test defect).
- 不明: whether the two tests pass or skip on the CI runner.
- 不明: whether other firejail-dependent tests of the repository fail under WSL2 only when run with the integration marker.

## AI Implementation Instruction
- Reproduce and state the cause before changing any test.
- Skip only through a probe of the mechanism, with a reason in the file's existing convention; never skip by host name and never weaken an assertion.
- Stop and report if the cause is a defect of the sandbox contract.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-172912
- **Related target files**: `tests/integration/test_shell_firejail_isolation.py`, `scripts/mcp_servers/shell/shell_sandbox_contract.py`
