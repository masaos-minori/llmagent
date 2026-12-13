# Find and fix why the shell limit-signal test sees a different signal on CI

## Priority
Medium

## Summary
`test_the_limit_signal_the_runner_applies_is_recorded_as_the_limit_kind` in `tests/mcp_servers/shell/test_subprocess_runner.py` still fails on CI after the host-dependence fixes: the runner records `signal_exit` where the test expects `resource_limit_kill`, so the child died from a signal other than the two limit signals. It passes on the development host. The outcome is that the actual signal and the cause on CI are identified, and the test (or the runner, if the cause is a runner defect) is fixed so the test passes on CI.

## Background
- Evidence (confirmed, CI log of run 49076095831, commit `e0b3571f0`, `Run tests` step): the test fails with `assert record.termination_kind == "resource_limit_kill"` at `tests/mcp_servers/shell/test_subprocess_runner.py:289`, the value being `signal_exit`. The other four shell tests that failed before (`TestBoundedPartialOutput`, `TestResourceCleanup`, `TestLeakCheck`, `TestSingleNormalizedPlan`) pass in that run, as does every other test of the module.
- Evidence (confirmed, repository): `scripts/mcp_servers/shell/subprocess_runner.py:252-266` maps a negative return code to `resource_limit_kill` only for `SIGXCPU` and `SIGXFSZ` (`scripts/mcp_servers/shell/subprocess_runner.py:26`) and to `signal_exit` for any other signal. So on CI the child died from a signal that is neither of them, or the return code was recorded differently; the CI log does not show the signal number, because the failing assertion compares only the kind.
- Evidence (confirmed, local run on the development host): with the same code the test passes (`uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py -q -n0` gives 19 passed). The test runs `sh -c "exec dd if=/dev/zero of=f.bin bs=1024 count=2000"` with the file-size limit patched to 1 MB for one call; the local child dies from `SIGXFSZ`.
- History: before commit `e0b3571f0` the same test failed on CI with `'nonzero_exit' == 'resource_limit_kill'`, which was the shell forking `dd` under the 64-task limit (`Cannot fork`) and then reporting a signal death as exit status 153. Both causes were removed in that commit (the limit lifted, and `exec dd`), after which CI reports `signal_exit`: the cause of the remaining failure is a different one. It belongs to the archived plan `shellci001`, whose step 4 (the CI check) is still `In Progress`.

## Problem
On the CI runner the child of this test dies from an unidentified signal that the runner does not attribute to a resource limit. It is unknown whether this is a CI environment difference (the runner image, its `dd`, or a process setting such as an ignored signal), a defect in how the runner delivers or classifies the limit signal, or a test assumption. The test keeps the `test` job red together with the baselined legacy memory failures.

## Reason for Change
The shell limit attribution is a behavior the test is the only proof of; a failure that is not understood either hides a real defect in the attribution or leaves a test that cannot pass on the project's own CI. Nothing makes it time-sensitive beyond the red job, but each push re-runs it.

## Implementation Intent
- First make the failure observable: have the assertion report the return code, the signal number, and the stderr of the record when the kind is not the expected one, so one CI run shows the signal. That is a test-only diagnostic.
- Then decide by the observed signal: a signal that the limit legitimately delivers on that host but that the runner does not list is a runner question to raise with the owner of the shell limit contract; a signal that the environment delivers (for example a kill by a sandbox or a different file-size handling by the tool) is a test assumption to rework; do not widen `RESOURCE_LIMIT_SIGNALS` to make the test pass without the owner's decision.
- Keep the production behavior unchanged until the cause is known.

## Target Files or Areas
- `tests/mcp_servers/shell/test_subprocess_runner.py`
- `scripts/mcp_servers/shell/subprocess_runner.py` (read first; a change here only after the cause is known and the owner decides)
- `scripts/mcp_servers/shell/shell_service_static_helpers.py` (read: the limit values and `set_resource_limits`)

## Required Changes
- Add the diagnostic to the failing assertion and push it, so a CI run records the return code and signal number.
- Read the signal from that CI log and state the cause with evidence.
- Fix the test or raise the runner question, according to the cause; the fix must keep proving that the file-size limit stops the write and that the death is attributed to the limit.
- Confirm in a CI run that the test passes.

## Constraints
- Do not add `SIGKILL` or another signal to `RESOURCE_LIMIT_SIGNALS`, and do not skip, xfail, or deselect the test, to make it pass.
- The production limit values and the runner's classification stay unchanged unless the cause shows a runner defect and the owner agrees.
- The diagnostic must not change what the test asserts.

## Acceptance Criteria
- A CI log shows the return code and signal number of the failing call (from the diagnostic).
- The cause is stated in the issue's follow-up work with that evidence.
- After the fix, the test passes in a CI run (read from the run log) and on the development host.
- `uv run pytest tests/mcp_servers/shell -q` passes on the development host, and the other four shell tests keep passing.

## Testing Expectations
- The test itself, on the development host and in CI.
- `uv run ruff format --check`, `uv run ruff check` on the changed file, and `uv run python tools/run_validation_gates.py`.
- If a runner change is decided, tests for the new classification in the runner's own test module.

## Documentation Impact
Documentation update is not expected. If the cause shows that the documented limit attribution is wrong or incomplete, record the intent and boundary in the Shell MCP document that owns the limit contract.

## Out of Scope
- The legacy memory surface inventory failures of the `test` job, the `ruff format` failure of two other test files, and the firejail integration tests that fail on the development host.
- Any change to the production limit values, and any change to the other four shell tests.

## Dependencies
N/A: none. The sibling check (open issues and in-flight plans naming this test, `SIGXFSZ`, or `resource_limit_kill`) found only the archived plan `shellmcp002` and `shellci001`; no open item covers this failure. The archived plan `shellci001` is left with its CI-check step pending until this is resolved.

## Unresolved Questions
- 不明: which signal (or return code) the child has on CI. The CI log shows only the kind. The diagnostic exists to answer this.
- 不明: whether the cause is the runner image (its `dd`, its shell, or a sandbox setting), the way Python starts the child on that runner (for example an ignored `SIGXFSZ` inherited through `preexec_fn`), or a defect in the runner's classification.
- 不明: whether a file-size limit set in the child is observed the same way under a container runtime as on a host.

## AI Implementation Instruction
- Start with the diagnostic; do not guess the cause or change the runner before a CI run shows the signal.
- Keep the change minimal, test-only until the cause is known, and do not weaken the test.
- If the cause is a runner defect or a contract question, stop and report it instead of changing `scripts/`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-153620
- **Related target files**: `tests/mcp_servers/shell/test_subprocess_runner.py`, `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/shell/shell_service_static_helpers.py`
