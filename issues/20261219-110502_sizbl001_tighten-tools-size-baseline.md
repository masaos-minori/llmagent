# Tighten the tools module-size baseline after the shrinks

## Priority
Low

## Summary
Re-record the four shrunk entries in `tools/check_module_size_tools_baseline.txt` at their current byte sizes so the recorded ceilings equal the accepted state and the growth gate cannot silently grandfather small regrowths.

## Background
- The `tools/` size gate keeps grandfathered ceilings in a baseline file; a baselined file that shrank is reported as `IMPROVED BASELINE ENTRIES - tighten with --update-baseline` but does not fail (Explicit in code, `tools/check_module_size.py`).
- A live run on 2026-12-19 at HEAD 2c87388b8 reported four improved entries: `check_compat_shims.py` 35814 to 35513 B, `check_docs_consistency.py` 40574 to 40515 B, `check_docs_quality.py` 34267 to 33789 B, `generate_reference_table.py` 53657 to 53651 B; three entries unchanged (Operationally observed, the tool's own output).
- This is the follow-up recorded as UNK-03 of the stale002 plan (`plans/20261219-081239_stale002_import-coverage-wording.md`): that plan excluded the tightening because rewriting the whole baseline was outside a wording batch. The `--update-baseline` restraint in the older wfload001 work was that plan's own constraint and does not bind here (Confirmed by the recorded UNK-03 reasoning).

## Problem
Four baseline entries overstate their file's accepted size by 6 to 478 B. While they stay loose, the same amount of new growth in those files passes silently as grandfathered instead of failing the gate.

## Reason for Change
A minutes-long hygiene task whose cost only grows if deferred: each later edit can add drift that a future re-baseline would have to fold in without a fresh decision.

## Implementation Intent
Use the checker's own baseline-update path for the `tools/` invocation, or manually re-record the four entries, and commit only the baseline-file diff. The shared baseline-notes base keeps comment blocks with their entries during a rewrite; verify the resulting file changes only the four size values.

## Target Files or Areas
- `tools/check_module_size_tools_baseline.txt`
- `tools/check_module_size.py` (run only, not edited)

## Required Changes
- Tighten the four improved entries to their current byte sizes.
- Re-run the `tools/` invocation of the size checker and confirm it reports no improved-entry and no violation lines.

## Constraints
- Determine the update path's behavior from the tool itself before running it (`rules/ai-execution.md` Repository Tool Usage): it must preserve baseline comment notes and leave the other entries' values unchanged.
- The commit touches only the baseline file; no `tools/` source file is edited.

## Acceptance Criteria
- Every baseline entry equals its file's current byte size.
- The `tools/` size-check run reports OK with no `IMPROVED BASELINE ENTRIES` section.
- CI, which runs the same gate, is green.

## Testing Expectations
- The `tools/` invocation of `tools/check_module_size.py` (its pre-commit/CI hook form) is the verification; no source tests are affected.

## Documentation Impact
- None. No documentation states these sizes.

## Out of Scope
- Splitting or refactoring any baselined `tools/` file to bring it under the 32768 B limit.
- Any change to `tools/check_module_size.py` behavior or limits.
- Other baseline files: `check_module_size_baseline.txt` (`scripts/`), docs and skills size baselines.

## Dependencies
- Source unknown: UNK-03 of `plans/20261219-081239_stale002_import-coverage-wording.md`.

## Unresolved Questions
- N/A: none.

## AI Implementation Instruction
Prefer the checker's documented update invocation scoped to the `tools/` run; if its rewrite touches anything beyond the four size values, revert and re-record only those four lines from measured `stat` sizes. Commit only the baseline file with a message naming the four entries. Do not "fix" a tool file to reduce its size.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-081239_stale002_import-coverage-wording.md` (UNK-03 follow-up)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-110502
- **Related target files**: `tools/check_module_size_tools_baseline.txt`; `tools/check_module_size.py`
