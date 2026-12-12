# Narrow the `check-compat-shims` scan or record why the full-tree scan is required

## Priority
Low

## Summary
The `check-compat-shims` hook costs 19.83 s on a full-tree run and always scans the whole default
set even when one file is staged. Determine which part of its work needs the whole tree, and either
narrow the scan or record the reason it cannot be narrowed.

## Background
- Measured 2026-12-12 on a 4-thread Intel N100 host at `b8f2ccf25`, one hook per run with
  `uv run pre-commit run <id> --all-files`: `mypy` 21.29 s, `check-compat-shims` 19.83 s. Together
  they are 41.12 s, 74% of the 55.670 s full-tree hook aggregate. Each isolated hook run includes
  about 0.3 s of `uv` and `pre-commit` startup, so 19.83 s is the per-hook maximum, not a floor.
- On a typical docs-only staged set the hook is skipped: the staged-set measurement (5.106 s, 7 hooks
  ran, 20 skipped) does not include it. It fires on `scripts/**.py`, `docs/**.md`, `tests/**.py`, and
  its own tool files (`.pre-commit-config.yaml:41`).
- `pass_filenames: false` (`.pre-commit-config.yaml:40`), so `main()` scans the default set
  `scripts/`, `docs/`, `tests/`, `tools/` (`tools/check_compat_shims.py:715-718`, `723-732`), not the
  staged files. The hook entry adds `--check-removed-names --check-doc-symbols`
  (`.pre-commit-config.yaml:38`).
- `.github/workflows/ci.yml` has no `check_compat_shims` step, so the tool's help text claim that
  "CI and pre-commit pass this flag" (`tools/check_compat_shims.py:675-681`) is not true for CI.
  `rules/tool-gates.md:40` maps the no-shims claim to this tool but does not state when CI runs it.

## Problem
The second most expensive commit-time hook does work that may not be needed for the files that
changed, and its CI-parity basis is stated inconsistently, so the scan scope cannot be evaluated.

## Reason for Change
The hook cost is now measured, so the scan scope can be judged against what each check actually
needs: `--check-removed-names` reads only `docs/*.md` entries from a persisted registry, and
`--check-doc-symbols` needs definitions under `scripts/`, which a staged-file scan cannot see.

## Implementation Intent
Measure per-check cost, separate the checks that require the whole tree from those that can take the
staged files, and apply the narrow form only where coverage is unchanged; otherwise record the reason
for the full-tree scan in `rules/tool-gates.md` and correct the CI claim in the tool's help text.

## Target Files or Areas
- `tools/check_compat_shims.py`
- `.pre-commit-config.yaml`
- `rules/tool-gates.md`

## Required Changes
- Measure the tool with the hook's flags on the full default set and on a single staged file, twice
  each, and record wall times, commands, and exit codes.
- Split the measured cost per check (`--check-removed-names`, `--check-doc-symbols`, base shim scan)
  so the share that requires the whole tree is known.
- If a check can take staged filenames without losing a finding, change the hook to pass filenames
  for that check only and record the measured saving.
- Correct `tools/check_compat_shims.py`'s help text claim about CI, which no workflow step supports,
  or add the CI step if the intended contract is that CI runs it; the recommended option is to fix
  the help text, because `rules/tool-gates.md:40` does not record a CI run for this tool.

## Constraints
- Do not drop the hook, reorder it, or weaken its scope, and do not use `--no-verify`
  (`AGENTS.md` Policy, the parent Issue's Constraints).
- Coverage must not shrink: a narrow scan that can miss a finding is not a win. Confirm with the test
  that reads `.pre-commit-config.yaml` for gate parity (`tests/tools/test_run_validation_gates.py:50`,
  `tests/tools/test_no_compatibility_policy_gate.py:231`).
- `pass_filenames: false` cannot be dropped for a check that needs the whole tree.
- Do not raise a covered-instruction-file size ceiling; run
  `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` before and after an edit.
- Owner decision required before any scan-scope change, because it changes what the gate verifies.

## Acceptance Criteria
- The per-check wall times and the full-tree versus staged comparison are recorded with host, date,
  commands, and exit codes; the baseline is 19.83 s at `b8f2ccf25`.
- Either a check is narrowed with the measured saving recorded, or the full-tree requirement is
  recorded as a reason in `rules/tool-gates.md`.
- The CI claim in `tools/check_compat_shims.py` is either removed or made true by a CI step.
- `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py` exit 0.

## Testing Expectations
- Existing tests must stay green: `uv run pytest tests/tools/test_check_compat_shims.py
  tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py -q`.
- Add a test only if a check's scan scope changes, covering both the narrow and the full form so the
  coverage guarantee is pinned.
- Re-measure the hook after the change with `uv run pre-commit run check-compat-shims --all-files`.

## Documentation Impact
- `rules/tool-gates.md` row for this tool: the scan scope and whether CI runs it.
- `tools/TOOL_DESCRIPTIONS.md`: the tool's usage line, kept in sync with the help text
  (`rules/tool-gates.md` tool-inventory row).
- `docs/*.md`: `N/A: no docs document the hook set or its timings`.

## Out of Scope
- Speeding up individual doc or source files that the tool reports.
- Any other hook, and any change to CI's gate set beyond this tool's own row.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether the intended contract is that CI runs this tool, given the help text and the absence of a CI
  step (`Needs confirmation`; the recommended option is to fix the help text).
- Whether `--check-doc-symbols` can be scoped to the docs files that changed while still resolving
  definitions under `scripts/` (`不明`, needs the per-check measurement).

## AI Implementation Instruction
Measure per check before changing the scan scope. Report commands and exit codes. Do not narrow a
scan that can miss a finding, and do not change the CI contract without owner confirmation.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-214456_hookperf001_hook-and-suite-timing.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-215343
- **Related target files**: `tools/check_compat_shims.py`, `.pre-commit-config.yaml`, `rules/tool-gates.md`
