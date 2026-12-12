# Decide whether the mypy hook can drop `--no-incremental`

## Priority
Low

## Summary
The `mypy` hook is the single most expensive commit-time hook, 21.29 s on the full tree, and its
`--no-incremental` flag is the part of it that might be removable. Decide whether the flag is
required, and if it is not, remove it; otherwise record the reason.

## Background
- Measured 2026-12-12 on a 4-thread Intel N100 host at `b8f2ccf25`, one hook per run with
  `uv run pre-commit run <id> --all-files`: `mypy` 21.29 s, which is 38% of the 55.670 s full-tree
  hook aggregate. The next hook, `check-compat-shims`, is 19.83 s; together they are 74%.
- Each isolated hook run includes about 0.3 s of `uv` and `pre-commit` startup, so 21.29 s is the
  per-hook maximum, not a floor: a run that scans only changed files cannot go below that startup.
- `rules/toolchain.md:64` records why `--no-namespace-packages` is required (module-name resolution
  and the `warn_unused_ignores` verdict against CI). No ADR, Known Deviation, or rule records a
  reason for `--no-incremental`; `rules/toolchain.md:64` states only that CI and the hook both run
  mypy with it.

## Problem
The largest commit-time cost has no recorded justification, so it cannot be evaluated: a reader
cannot tell whether removing `--no-incremental` is a safe one-line win or a CI-parity change.

## Reason for Change
The commit path is now measured (5.106 s for the hooks on a typical docs-only staged set, 2.154 s
for the gates), and the two dominant hooks account for 74% of the full-tree hook time. A speed win
is only available where a flag's purpose is confirmed unnecessary.

## Implementation Intent
Check whether mypy's cached result with `--no-incremental` differs in verdict from CI's run, using
a controlled comparison on the same tree, then either remove the flag or record its reason.

## Target Files or Areas
- `.pre-commit-config.yaml`
- `rules/toolchain.md` (section on mypy flags, `rules/toolchain.md:64`)

## Required Changes
- Run the mypy hook with and without `--no-incremental` on the same tree, twice each (cold cache
  and warm cache), and record the wall times, the commands, and the exit codes.
- Compare the two verdicts for any difference, in particular `warn_unused_ignores` findings.
- If the verdict is identical and CI parity is preserved, remove `--no-incremental` from the hook
  and record the measured saving. If the verdict can differ, keep the flag and add its reason to
  `rules/toolchain.md:64` as a `Needs Confirmation` item for the owner.

## Constraints
- Do not drop the hook, reorder it, or weaken its scope (`rules/toolchain.md:64` CI-parity rule).
- No change to CI's mypy invocation in this Issue.
- Do not raise a covered-instruction-file size ceiling; run
  `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` before and after an edit.
- Owner decision required before the flag is removed; the recommended option is to keep the flag
  until a controlled comparison shows the verdict is identical, because CI parity is a documented
  contract and a speed gain cannot override it by itself.

## Acceptance Criteria
- The comparison measurements, commands, and exit codes are recorded, on a named host and date.
- Either the flag is removed with the measured saving recorded, or its reason is recorded in
  `rules/toolchain.md` as an owner-confirmed or `Needs Confirmation` statement.
- `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py` exit 0.

## Testing Expectations
- No new test: the hook's gate-parity tests (`tests/tools/test_run_validation_gates.py`,
  `tests/tools/test_no_compatibility_policy_gate.py`) read `.pre-commit-config.yaml` and must stay
  green.
- Re-measure the hook with `uv run pre-commit run mypy --all-files` after the change and record the
  wall time; the recorded baseline is 21.29 s at `b8f2ccf25` on the 4-thread Intel N100 host.

## Documentation Impact
- `rules/toolchain.md` section 2 (Type check): the flag's reason or its removal, and the measured
  hook cost with host and date.
- `docs/*.md`: `N/A: no docs document the hook set or its timings`.

## Out of Scope
- Speeding up mypy by narrowing the files it scans, cache directory changes, or splitting the hook.
- Any other hook.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether `--no-incremental` exists for CI parity or for cache correctness (`不明`; the comparison
  in Required Changes is the first task of this Issue).
- Whether the same comparison holds on CI's runner, which cannot be measured from the current host.

## AI Implementation Instruction
Measure before changing anything; report commands and exit codes. Do not weaken the hook. Do not
remove the flag without the owner's confirmation, since the reason for it is not recorded.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-214456_hookperf001_hook-and-suite-timing.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-215343
- **Related target files**: `.pre-commit-config.yaml`, `rules/toolchain.md`
