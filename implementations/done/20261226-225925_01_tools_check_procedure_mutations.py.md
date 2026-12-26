## Goal
Add the up-front required-key validation (exit `2` + `environment_error:`, no write; `REQ-001`, `REQ-003`) and make the `caught` decision three-way so only pytest exit `1` is caught and any other non-`0`/`1` exit is a `runner_error` (new) finding (exit `1`; `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the spec-entry validation pass, the `caught` decision at `:93`, and the docstring exit-code line at `:14-15` extended to name the runner error.

## Assumptions
- The owner decision is FIX (Plan Design): a broken spec reporting success is the one failure mode a validation tool must not have, the docstring already documents exit `2` for input errors, and no caller distinguishes exit `1` from `2` (the checker is hand-run only).
- pytest exit codes: `0` pass, `1` tests failed, `2` interrupted, `3` internal error, `4` usage error, `5` no tests collected; only `1` means a mutation was caught.
- The required keys are exactly `file`, `edits`, `tests` — `name` stays optional (`check.get`) and `expect` is not read by the checker.

## Design decisions
- Up-front validation pass (UNK-01): iterate every spec entry before the mutation loop and require `file`/`edits`/`tests`; on a violation print `environment_error: <name>: missing required key '<key>'` to stderr and return `2` without writing any file, reusing the existing `environment_error:` + exit-2 pattern.
- `caught` becomes three-way (UNK-02): pytest exit `1` is caught, exit `0` survived, any other exit appends a `runner_error: <name> (pytest exit <code>)` finding (checker exit `1`) inside the existing `try`, so the `finally` still restores the file.

## Alternatives considered
- Re-document the two weaknesses as intended instead of fixing them: rejected in the Plan Design (the docstring already states the fixed contract; a validation tool that reports success for a broken spec is untrustworthy).

## Implementation
### Target file
`tools/check_procedure_mutations.py`

### Procedure
1. After the non-empty-array check and before `findings` is built, add the validation loop: for each entry, require it to be a dict (else `environment_error: check <index> is not an object`, exit `2`) and require each of `file`, `edits`, `tests` (else `environment_error: <name>: missing required key '<key>'`, exit `2`). Nothing is written before this point, so a malformed spec never triggers a partial write (REQ-001, REQ-003).
2. Replace `caught = result.returncode != 0` with the three-way branch: code not in `(0, 1)` prints `<name>: runner_error (exit <code>)`, appends `runner_error: <name> (pytest exit <code>)` to `findings`, and continues (the `finally` at `:102-103` still restores the file); code `1` keeps the `caught` line; code `0` keeps `survived` plus the `mutation_survived` finding (REQ-002).
3. Extend the docstring exit-code line at `:14-15`: exit `1` now also covers a runner error; keep the restore guarantee sentence unchanged.

### Method
- Stdlib only, no new imports; the validation reuses the existing `environment_error:` + exit-2 print pattern (the style at `:54`/`:60`/`:65`).

### Details
- A non-dict entry (e.g. a bare string) is reported as an input error rather than raising `AttributeError` from `check.get`; the message names the entry index.
- The general "only exit `1` is caught" rule subsumes the tested `4`/`5` cases (UNK-02); `2`/`3` share the same branch.

### Companion test files
- `tests/tools/test_check_procedure_mutations.py` (Plan target row 2; the row has no own procedure doc — the pin flip is executed with this procedure)
  - Procedure: remove the two `@pytest.mark.characterization` markers; rename the defs to `test_spec_entry_missing_a_key_exits_two_with_environment_error` (new) (assert exit `2`, stderr starts with `environment_error: `, names the missing key per parametrization, target file untouched, `stub.calls == []`) and `test_pytest_usage_failure_is_a_runner_error` (new) (parametrized `4`/`5`: assert exit `1`, output carries `runner_error: m (pytest exit <code>)` and no `caught` line, target file restored); rewrite the module docstring's "two measured weaknesses" note to the fixed contract.
  - Validation: `uv run pytest tests/tools/test_check_procedure_mutations.py -q` (all defs pass, no characterization marker left).

## Compatibility considerations
- The `caught`/`survived` output lines for pytest exits `0`/`1` and the whole restore contract are unchanged; only broken-runner verdicts move from `caught` (exit `0`) to `runner_error` (new) (exit `1`), and malformed specs from `KeyError` to exit `2`.

## Security considerations
- The checker writes only the mutated source file and restores it in a `finally`; the new error paths preserve the restore guarantee (the validation path writes nothing).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_procedure_mutations.py -q`: all defs pass with the corrected pins (`REQ-004`).
- Then the standard gate sequence (`rules/toolchain.md`).

## Completion criteria
- A spec entry missing any required key exits `2` with an `environment_error:` line and no file write; stubbed pytest exits `4`/`5` produce a `runner_error` (new) finding with exit `1` and a restored file; exits `0`/`1` verdicts are unchanged.

## Out of Scope
- The spec JSON schema beyond required-key validation (`name` optional, `expect` not read).
- Running the checker from a gate or hook: separate decision, no caller change.
- The `check_import_cycles.py` relative-import deviation: tracked in `impcyc001` (done).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the up-front required-key validation pass (exit 2, no write) | Completed | 20261226-230234 | 20261226-230234 | up-front validation loop added after the non-empty-array check: non-dict entry prints environment_error: check <index> is not an object, a missing file/edits/tests key prints environment_error: <name>: missing required key '<key>', both return 2 before any write (UNK-01) |
| 2 | Make the caught decision three-way (runner_error for other exits) | Completed | 20261226-230234 | 20261226-230234 | caught decision is three-way: pytest exit 1 caught, 0 survived, any other code prints <name>: runner_error (exit <code>), appends the runner_error finding, continues inside the try so the finally restores the file; docstring exit-code lines extended to name the runner error and the required-key input error |
| 3 | Flip the two characterization defs to contract pins and update the companion docstring | Completed | 20261226-230234 | 20261226-230234 | two characterization defs flipped to contract pins and renamed (test_spec_entry_missing_a_key_exits_two_with_environment_error, test_pytest_usage_failure_is_a_runner_error); module docstring rewritten to the fixed contract; ROOT_DIR line reference refreshed to :27 |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-230234 | 20261226-230234 | companion 18 passed (3 missing-key cases, 2 runner_error cases, the caught/survived regression guards, the restore states); live CLI probe: spec entry missing file exits 2 with the environment_error line; mypy Success on 2 sources; ruff clean; fast validation gates all Pass; awaiting end-of-batch full suite |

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
- **Source issue**: issues/20261225-124541_procmut001_check-procedure-mutations-exit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-100608_procmut001_check-procedure-mutations-exit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-225925
- **Related target files**: `tools/check_procedure_mutations.py`, `tests/tools/test_check_procedure_mutations.py`
