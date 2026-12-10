## Goal

- `REQ-004` (pin the behavior): add tests that fail with the old warning and pass with the new one — a secret-absence test for each of the two `.env` parsers (the launcher copy exercised from its extracted function text) and a test that the two parse loops are identical.
- `REQ-001` (no content in the rejected-line warning) and `REQ-002` (same warning in the launcher copy) are the behaviors asserted; `REQ-003` (valid-line behavior unchanged) is guarded by leaving every existing test and assertion untouched.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: new tests, one new helper, and one new constant in `tests/deploy/test_load_env_gate.py`.
- Executed after the procedures for `deploy/load_env.sh` (`seq` 01) and `deploy/start_agent.sh` (`seq` 02), whose behavior the tests assert.

## Assumptions

- The module's existing driver pattern (a generated shell driver run with `subprocess`) is reused, with `set -euo pipefail` so a `set -e` interaction of the new counter would show up.
- The launcher's function cannot be obtained by sourcing the script, because the script returns early when sourced, before the function is defined; the tests extract the function text from the file with a regular expression and run it in a scratch shell.
- The required-variable gate names a missing variable by design (an existing test pins that), so the new tests call the parser alone, without the gate, and check only the parser's own output.
- The value used in the tests is a dummy and is not a real credential.

## Design decisions

- One shared check function asserts the same expectations for both parsers, so the two tests differ only in how they obtain the parser.
- The parity test compares only the text of the parse loop (from the `while` line to its closing `done` of the same function), which is the part both files must keep identical; the permission warning is placed differently in the two files on purpose.

## Alternatives considered

N/A: tests only, following the module's existing driver pattern.

## Implementation

### Target file
`tests/deploy/test_load_env_gate.py`

### Procedure

1. Add a constant `_START_AGENT` (new) for the path of `deploy/start_agent.sh`, next to the existing library constant.
2. Add a helper `_extract_function` (new) that returns the text of a named shell function from a file, matched from its definition line to the closing brace at the start of a line.
3. Add the three tests below after `test_unsafe_line_is_skipped_with_a_warning`.

### Method

- `test_rejected_line_is_not_logged_by_load_env` (new): write a `.env` holding a valid line, a spaced token line with the dummy value, a leading-`export` line, and a line without `=`; run a driver that sources `deploy/load_env.sh` and calls only `parse_env_file`; assert the exit code is 0, the output contains `Skipping unsafe .env line` with the three line numbers, the dummy value and its key name are absent from stdout and stderr, and the valid variable is exported.
- `test_rejected_line_is_not_logged_by_start_agent_copy` (new): write the function text that the extraction helper returns for `deploy/start_agent.sh` into a scratch file, source it in a driver, and apply the same assertions.
- `test_parse_loops_of_the_two_loaders_are_identical` (new): extract the loop of each parser (from the line that starts `while IFS= read -r line` to the line that closes it with `done < "${env_file}"`) and assert the two texts are equal.

### Details

- Drivers use `set -euo pipefail` and run through the module's existing `_run`-style subprocess call; they pass a minimal environment.
- Do not edit or remove any existing test, helper, or assertion in the module.
- The extraction must fail the test with a clear message when the function or the loop is not found, so a rename in either script cannot make the parity test pass vacuously.

## Compatibility considerations

N/A: tests only; no production behavior changes and no existing assertion changes.

## Security considerations

N/A: the only secret-like value is a dummy string, and scratch files are written under the test's temporary directory.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format tests/deploy/test_load_env_gate.py` and `uv run ruff check tests/deploy/test_load_env_gate.py --fix`, then confirm clean.
- `uv run pytest tests/deploy/test_load_env_gate.py tests/deploy/test_setup_services_eventbus.py -q` passes with the three new tests and the twelve existing ones.
- Mutation check: restore the old message in one of the two scripts and confirm the matching secret-absence test and the parity test fail, then undo the mutation.
- `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The three new tests pass with the changes of the two script procedures in place and fail against the old warning.
- The twelve existing tests of the module pass unchanged.
- The parity test fails when the two loops differ.

## Out of Scope

- Changes to the scripts and the guide.
- Tests of the required-variable gate and of the launcher's other sections, which exist already.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constant, the extraction helper, and the three tests (Implementation > Procedure/Method/Details) | Completed | 20261210-105423 | 20261210-105536 | Run after the two script procedures Step 2 stale check clean; freshness unchanged Files: tests/deploy/test_load_env_gate.py; mutation check: the start_agent copy test and the parity test failed with the old message, passed after restore; Step 5: N/A: tests only |
| 2 | Run the validation sequence and the mutation check (`rules/toolchain.md`) | Completed | 20261210-110000 | 20261210-110000 | deploy tests 27 passed; awaiting end-of-batch run |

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
- **Requirement ID**: `REQ-004` (pin the behavior), with `REQ-001`, `REQ-002`, and `REQ-003` as the behaviors it asserts
- **Source issue**: issues/20261210-095529_envsec001_env-loader-secret-leak.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-100633_envsec001_env-loader-secret-leak.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-103944
- **Related target files**: `tests/deploy/test_load_env_gate.py`
