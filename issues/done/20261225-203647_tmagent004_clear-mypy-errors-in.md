# Clear mypy errors in tests/agent top-level files, group 3 of 4

## Priority
Low

## Summary
15 top-level files of `tests/agent` from `test_removed_config_keys_rejected.py` to `test_signal_handler.py` reports 200 mypy errors in 15 files (measured 2026-12-25). Clear them with types only and add those files, one entry per file to the mypy gate.

## Background
`rules/toolchain.md` section 2 records the decision to extend the mypy gate to test code in steps (the Plan testmypy001, implemented 2026-12-25) and the measured per-directory backlog. The gate now covers `scripts/`, `tools/`, `tests/eventbus`, `tests/deploy`, `tests/docs` and three named test files. Each remaining directory is cleared and added on its own, because one run over all of `tests/` stops on duplicate `conftest` modules. This Issue is one slice of that backlog. Sibling issues (tmagent001 to tmagent003 and tmagent005) edit the same gate lines: implement one at a time and re-read the lines first.

## Problem
Measured 2026-12-25 with `uv run mypy --no-namespace-packages <scope>`: 200 errors in 15 files. Most frequent codes: `attr-defined` 46, `union-attr` 45, `method-assign` 38, `arg-type` 31, `no-any-return` 11. Files with the most errors: `tests/agent/test_repl.py` 96, `tests/agent/test_repl_shutdown_machine.py` 34, `tests/agent/test_resource_shutdown_coordinator.py` 17, `tests/agent/test_repository_gateway.py` 14, `tests/agent/test_session_message_repo.py` 8, `tests/agent/test_session_restore.py` 7. New type errors in these files are invisible to CI, so they accumulate. The counts in `rules/toolchain.md` were taken before the `tests/conftest.py:411` fix and are one higher for the directories that import it (`tests/tools` 30, `tests/integration` 49, `tests/mcp_servers` 557, `tests/agent` 1097; current values 29, 48, 556, 1096).

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), then add those files, one entry per file to the four places that name the mypy command and update the backlog paragraph in `rules/toolchain.md`. Planning may split a very large file; it must not widen the scope.

## Target Files or Areas
- `tests/agent/test_removed_config_keys_rejected.py`
- `tests/agent/test_repl.py`
- `tests/agent/test_repl_input_controller.py`
- `tests/agent/test_repl_shutdown_machine.py`
- `tests/agent/test_repository_gateway.py`
- `tests/agent/test_resource_shutdown_coordinator.py`
- `tests/agent/test_security_audit_config_isolation.py`
- `tests/agent/test_session_memory_boundary.py`
- `tests/agent/test_session_message_repo.py`
- `tests/agent/test_session_persister.py`
- `tests/agent/test_session_restore.py`
- `tests/agent/test_session_store_repo.py`
- `tests/agent/test_session_title_preservation.py`
- `tests/agent/test_shutdown_budget.py`
- `tests/agent/test_signal_handler.py`
- `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` (`[tool.mypy] files`), `tools/_validation_gate_toolchain.py` (the mypy command)
- `rules/toolchain.md` (backlog paragraph), `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` (only if they quote the scope)

## Required Changes
- Re-measure: `uv run mypy --no-namespace-packages <the files listed under Target Files>`.
- Fix every error in the scope with types only. An existing `type: ignore` that mypy reports as unused is deleted, not kept.
- Add those files, one entry per file to the mypy command in the four gate places, identically.
- Update the backlog paragraph in `rules/toolchain.md`: remove this slice, and correct the four counts named in Problem if they are still listed.

## Constraints
- Do not add `type: ignore` without a justification in the `# type: ignore[code]  # — reason` form (`rules/coding.md`); prefer fixing the type.
- No runtime change in tests: assertions, values and fixtures stay as they are. A production typing change (`scripts/`) found necessary is reported, not made here.
- The four gate places must stay identical to each other. Sibling issues (tmagent001 to tmagent003 and tmagent005) edit the same gate lines: implement one at a time and re-read the lines first.

## Acceptance Criteria
- `uv run mypy --no-namespace-packages <the files listed under Target Files>` reports no error.
- The CI mypy command, `tox.ini`, `pyproject.toml` `files` and `tools/_validation_gate_toolchain.py` all name those files, one entry per file and agree with each other; the bare `uv run mypy --no-namespace-packages --no-incremental` reports no error.
- The full test suite result is unchanged from before the change.
- No `type: ignore` was added without a justification.
- `rules/toolchain.md` no longer lists this slice as backlog.

## Testing Expectations
The mypy commands above; `uv run pytest <scope> -q -n logical` for the touched tests; `uv run python tools/run_validation_gates.py`; one full-suite run (`uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`) because test helpers and fixtures may be shared.

## Documentation Impact
`rules/toolchain.md` section 2 (backlog paragraph and the command line); `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` only if they quote the scope.

## Out of Scope
Other test directories and files; production code; changing mypy options in `pyproject.toml` other than `files`; the `pyright` run.

## Dependencies
N/A: none

## Unresolved Questions
None.  
## AI Implementation Instruction
Re-measure first; fix the errors file by file, running mypy on the file after each. Do not add `type: ignore` to pass. Edit the four gate places in one commit with the last fix, so CI is never red in between. Run the validation gates before committing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-203647
- **Related target files**: `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml`, `tools/_validation_gate_toolchain.py`, `rules/toolchain.md`
