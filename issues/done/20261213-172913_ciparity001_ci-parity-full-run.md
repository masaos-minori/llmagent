# Add a CI-parity option to the full validation gate so integration tests run before the push

## Priority
Medium

## Summary
The local full validation run deselects the `integration` marker (110 of 19708 tests) while the CI runs every test, so failures of integration-marked tests are found only after the push. Add an opt-in `--ci-parity` option to `tools/run_validation_gates.py` that runs the pytest gate as the CI does, with no marker filter. The default stays as it is. The outcome is that a developer can reproduce the CI's test selection locally in one command.

## Background
- Evidence (confirmed, repository): the `pytest` gate of the full mode runs `tests/` with `-m "not integration and not production_paths_allowed and not repo_scan"` (`tools/_validation_gate_toolchain.py:99-111`), the same filter that `rules/toolchain.md` section 7 documents (`rules/toolchain.md:138`). The CI runs `uv run pytest -v -n logical --cov=scripts --cov-report= --junitxml=report.xml tests/` and states that all tests run, none deselected (`.github/workflows/ci.yml:95`).
- Evidence (confirmed, session record of the 2026-12-13 CI investigations): the five shell failures of the `shellci001` and `shellci002` work carried the `integration` marker, so the local full run, which deselects it, never showed them; they were found by the CI run. Running the integration marker alone takes about 111 s wall (110 tests; 99 passed, 9 skipped, 2 failed on this host, see the dependency).
- The `rules/toolchain.md` section 7 filter is documented as a deliberate choice for local runs: it only removes tests, so a pass locally also passes in CI, while a miss locally may pass in CI (`rules/toolchain.md:143`); the converse, a local pass that fails in CI, is what these failures were.

## Problem
A local pass does not imply a CI pass for the integration-marked tests, and there is no single command to reproduce the CI's selection. The only way is to hand-write the pytest command, which is not reviewed and drifts from the CI's.

## Reason for Change
Each push cycle of 2026-12-13 found at least one failure only in CI, and a CI round trip costs about seven minutes plus the follow-up commits. An opt-in option costs nothing for runs that do not use it.

## Implementation Intent
Add `--ci-parity` (full mode only) that changes the `pytest` gate's selection to the CI's: no `-m` filter, so integration, `production_paths_allowed`, and `repo_scan` tests run. Keep the coverage flags and the `diff-cover` reuse of the coverage data as they are. The default invocation and the standard sequence stay unchanged. State the option in `rules/toolchain.md` section 7 and the tool's row.

## Target Files or Areas
- `tools/run_validation_gates.py`
- `tools/_validation_gate_toolchain.py`
- `tests/tools/test_run_validation_gates.py`
- `rules/toolchain.md` (section 7)
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row)

## Required Changes
- Add the `--ci-parity` option, valid only with `--full`; without `--full` it is a usage error.
- Make the `pytest` gate build its command without the `-m` filter when the option is set, and leave every other gate as it is.
- Print the selection in the gate's summary line so the run says it was the CI-parity run.
- Document the option and its cost (about 111 s more than the filtered run, measured on the development host) in `rules/toolchain.md` section 7 and the tool's row.

## Constraints
- The default full-mode command, the fast mode, and the drift check stay as they are.
- `uv run python tools/run_validation_gates.py drift` and the gate-coupling tests must still pass: the CI `lint` commands must keep a matching gate.
- No change to `.github/workflows/ci.yml`.

## Acceptance Criteria
- `--ci-parity --full` runs the pytest gate with no marker filter; the same command without the option is unchanged.
- `--ci-parity` without `--full` exits with the usage error code.
- The gate summary shows that the CI-parity selection was used.
- `rules/toolchain.md` and the tool's row state the option and its cost; the documentation checkers pass.

## Testing Expectations
- Unit tests in `tests/tools/test_run_validation_gates.py` for the command with and without the option, the usage error, and the summary line (patching the gate runner so the suite is not run).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed files, `uv run python tools/run_validation_gates.py drift`, and `uv run python tools/run_validation_gates.py`.
- One manual run of `--full --ci-parity` after the dependency below is resolved.

## Documentation Impact
Update `rules/toolchain.md` section 7 (intent: a CI-parity run on request; boundary: opt-in, the default filter stays; cost) and the tool's row in `tools/TOOL_DESCRIPTIONS.md`.

## Out of Scope
- Changing the default filter, the CI workflow, or the diff-cover threshold.
- Fixing the host-specific failures of the integration tests (the dependency below).
- Running the integration marker in fast mode.

## Dependencies
- Depends on: issues/20261213-172912_fjtest001_firejail-tests-host-specific.md | the two host-specific firejail failures should be skipped or fixed first, or every manual run of the option on the development host reports them as failures.

## Unresolved Questions
- 不明: whether `repo_scan` tests should be part of the CI-parity selection (the CI runs them; the local filter excludes them for time), a proposed answer is yes, because the option exists to match the CI.
- 不明: the additional time on the CI runner and on other hosts; the 111 s figure is from this host.

## AI Implementation Instruction
- Add behavior behind the new option only; keep the default and fast mode unchanged.
- Keep the gate coupling intact: run `drift` and the gate tests before reporting.
- Stop and report if the option cannot be added without changing a gate shared with fast mode.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-172913
- **Related target files**: `tools/run_validation_gates.py`, `tools/_validation_gate_toolchain.py`, `tests/tools/test_run_validation_gates.py`, `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`
