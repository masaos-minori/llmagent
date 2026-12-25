# check_procedure_mutations exit-code weaknesses

## Priority
Medium

## Summary
`tools/check_procedure_mutations.py` reports success in two situations its own docstring says must be
errors: a spec entry missing `file`, `edits`, or `tests` raises an uncaught `KeyError` (a traceback, no
exit code) where `:14-15` documents exit `2` for input errors, and any non-zero pytest exit is read as a
caught mutation, so a spec naming a test file that no longer exists (pytest exit `4`) or collecting
nothing (exit `5`) prints `caught` with checker exit `0`. Decide the intended behavior with the owner,
then fix the checker or re-document the deviation.

## Background
Measured during the `toolcheck001` companion-test cycle
(`plans/20261224-182309_toolcheck001_checker-companion-tests.md`, `UNK-01`), which filed this Issue
instead of freezing the behavior: the new companion module
`tests/tools/test_check_procedure_mutations.py` pins both weaknesses as
`@pytest.mark.characterization` defs (`test_spec_entry_missing_a_key_raises_key_error`,
`test_pytest_usage_failure_counts_as_caught`), and the deviation is recorded in the exit-code deviation
table of `tools/TOOL_DESCRIPTIONS.md`. The checker is the only thing that turns a procedure document's
`Validation plan` mutation entries into a verdict; it is invoked only by hand from a procedure cycle and
appears in no gate, hook, or CI step.

## Problem
- A malformed spec entry (`check["file"]` at `tools/check_procedure_mutations.py:73`, `check["edits"]`
  in `_apply`, `check["tests"]` in the runner argv) raises `KeyError` out of `main`, so a caller that
  maps exit codes (for example `run_validation_gates.py`, which maps any non-zero to `Fail`) sees a
  traceback instead of the documented exit `2`.
- The `caught` decision at `tools/check_procedure_mutations.py:93` is `result.returncode != 0`: a
  nonexistent test path (pytest usage exit `4`) or a selection that collects nothing (exit `5`) is
  printed as `caught` and the checker exits `0` — a spec whose test targets have moved reports success
  while verifying nothing.

## Reason for Change
The verdict a procedure cycle gets from this checker is only as trustworthy as its failure reporting.
Both weaknesses make a broken spec look like a passed check, which is the one failure mode a validation
tool must not have.

## Implementation Intent
Ask the owner which behavior is intended (the `UNK-01` question of the `toolcheck001` Plan): either fix
the checker — validate each spec entry's required keys and return `2` with an `environment_error:` line,
and treat pytest exits `4`/`5` as a distinct `runner_error` finding (exit `1`) instead of `caught` — or
amend the docstring and the registry row to record the measured behavior as intended. Whichever is
decided, update the characterization pins in the same change: a fixed checker turns each pin into a
contract pin, a confirmed deviation keeps the marker and drops the follow-up reference.

## Target Files or Areas
- `tools/check_procedure_mutations.py` (the `caught` line at `:93`, the spec reads at `:73`, `:77`, `:88`)
- `tests/tools/test_check_procedure_mutations.py` (the two characterization defs)
- `tools/TOOL_DESCRIPTIONS.md` (the `check_procedure_mutations.py` deviation row)

## Required Changes
- Record the owner decision (fix vs. re-document) in the Plan or this Issue's resolution.
- If fixing: validate required spec keys before any file write; distinguish pytest usage exits `4`/`5`
  from test failures; keep the restore guarantee at `:6` intact for every new error path.
- Update the two characterization defs and the registry row to match the decided behavior.

## Constraints
- The restore guarantee (`tools/check_procedure_mutations.py:6`, the `finally` at `:102-103`) must hold
  for every new error path.
- The fix must not change the exit `0`/`1` verdict for well-formed specs whose tests catch or miss a
  mutation.
- No gate or caller distinguishes exit `1` from `2` today (`run_validation_gates.py` maps any non-zero
  to `Fail`), so reclassifying an error is caller-safe.

## Acceptance Criteria
- A spec entry missing `file`, `edits`, or `tests` produces the decided behavior (exit `2` with an
  `environment_error:` line, or a documented deviation), and the companion test pin matches it.
- A stubbed pytest exit `4` or `5` produces the decided behavior (a `runner_error` finding with exit
  `1`, or a documented deviation), and the companion test pin matches it.
- `uv run pytest tests/tools/test_check_procedure_mutations.py -q` passes and the module writes nothing
  outside its fixture roots.
- `tools/TOOL_DESCRIPTIONS.md`'s deviation row for `check_procedure_mutations.py` matches the decided
  behavior and `uv run python tools/check_tool_descriptions_sync.py` reports `No issues found.`

## Testing Expectations
The two characterization defs in `tests/tools/test_check_procedure_mutations.py` are the regression
surface; they flip to contract pins (marker removed, citation updated) if the checker is fixed. No new
test module.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` deviation row update; the checker docstring at `:14-15` if the fix changes
the exit-code contract.

## Out of Scope
- Changing the spec JSON schema beyond required-key validation.
- Running the checker from a gate or hook (that is a separate decision).
- The `check_import_cycles.py` relative-import deviation (tracked separately in `impcyc001`).

## Dependencies
`plans/20261224-182309_toolcheck001_checker-companion-tests.md` (the Plan that filed this Issue and
holds the measurements); `issues/20261225-124541_impcyc001_check-import-cycles-relative.md` (the
sibling characterization Issue, independent).

## Unresolved Questions
- Whether the `KeyError` path and the usage-failure-as-`caught` path are defects to fix or intended
  behavior: no issue, ADR, or test records a decision, and the docstring contradicts the measurement.
  Needs owner confirmation; this Issue records the question, it does not assume the answer.

## AI Implementation Instruction
Read `tools/check_procedure_mutations.py` in full and the two characterization defs before changing
anything; the restore guarantee bounds every new error path. Do not re-pin what
`tests/tools/test_check_procedure_mutations.py` already pins. The owner decision on the Unresolved
Question must be recorded before the fix lands.

## Traceability
- **Workflow phase**: `code-implementation` (direct route, Phase 6 follow-up of the `toolcheck001` Plan)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261224-182309_toolcheck001_checker-companion-tests.md`
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-124541
- **Related target files**: `tools/check_procedure_mutations.py`, `tests/tools/test_check_procedure_mutations.py`, `tools/TOOL_DESCRIPTIONS.md`