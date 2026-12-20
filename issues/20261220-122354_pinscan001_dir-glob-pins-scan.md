# The Plan-time consumer scan does not cover a file added to a directory that tests count

## Priority
Medium

## Summary
Adding a file to a directory that a test counts through a glob (for example a new ADR under `docs/10_adr/`) is not a trigger of the consumer scan or of the pinned-count check in `skills/issue-to-plan/workflow-edge.md`. The Plan `filemerge001` added an ADR, missed three tests that pin the file count, and left the default selection with three deterministic failures. The outcome is a Plan-time check that covers this case.

## Background
- Fact: commit `c3ed60da0` (2026-12-20, Plan `plans/done/20261220-004357_filemerge001_small-file-merge-policy.md`) added `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`. Three tests that pin 17 files or 19 documents began to fail (issue `20261220-120055_adrpin001_adr-count-pins-fail.md`). They passed at the parent commit.
- Fact: `skills/issue-to-plan/workflow-edge.md` Step 3 runs the consumer scan for "a change to a persisted schema, a public API, or a shared constant, or the removal or rename of a class, method, function, or field" (lines 9 to 12). A new file in a directory is none of these.
- Fact: the same file's "Pinned counts" rule (lines 35 to 37) reads "search `tests/` for the changed list, table, or inventory". A directory of ADR files is not named as a list, table, or inventory, and the rule has no tool: it is a manual search.
- Fact: running `uv run python tools/scan_change_consumers.py --seed docs/10_adr` today lists `tests/tools/test_check_adr_structure.py` and `tests/tools/test_check_docs_structure.py` among its candidates. The tool could have pointed at the files; it was not run for this change type. It does not point at the pinned lines, so reading the candidates for count assertions stays manual.

## Problem
The step that exists to find tests broken by a change does not fire for "add a file to a directory", which is also how documents, configuration files, and tool scripts are added. A pinned count then surfaces only in the full-suite run, as a failure unrelated to the code.

## Reason for Change
The failure cost a baseline comparison in a later release unit (it appeared as three unexplained failures) and recurs with every new ADR until the tests or the check change.

## Implementation Intent
Widen the trigger wording of the consumer scan and the pinned-count rule to include adding or removing a file in a directory that a test enumerates (a glob over the directory). Prefer to give the check a mechanical form: either run the existing scan with the directory as the seed and read the candidates for length or count assertions, or add a small option to the scan that marks candidates containing a count assertion near a glob over the seed.

## Target Files or Areas
- `skills/issue-to-plan/workflow-edge.md` (Step 3, lines 9 to 12 and 35 to 37)
- `tools/scan_change_consumers.py` and `tests/tools/test_scan_change_consumers.py` only if the option is chosen
- Unknown: whether `skills/plan-to-implementation-procedure/` needs the same sentence for a procedure-time check

## Required Changes
- Name the directory-add and directory-remove case in the trigger of the consumer scan.
- Rewrite the pinned-count rule so the directory case is explicit and says which command to run.
- Decide whether to add the scan option; if yes, implement it with tests.
- Check `skills/issue-to-plan/quickref.md` for a copy of the trigger text and keep it in step.

## Constraints
- Skill size ceilings apply (`tools/check_skill_size.py --headroom` for each edited skill file; a baselined file must not grow past its recorded size).
- The scan reports candidates only; the wording must keep saying a missing candidate is not evidence of absence.

## Acceptance Criteria
- Both skill sentences name the directory case and the command.
- If the option is implemented: for the seed `docs/10_adr` it marks the two test files above, and its tests pass.
- `check_skill_size.py` and `check_skills_references.py` pass.

## Testing Expectations
- `uv run python tools/check_skill_size.py --headroom <edited files>`; the reference check.
- Tool tests only when the option is implemented.

## Documentation Impact
Yes: the two skill files. The aim is to make the trigger cover file addition and removal in directories that tests enumerate.

## Out of Scope
- Fixing the three failing tests (issue `adrpin001`).
- Re-planning `filemerge001`.

## Dependencies
- Related: `issues/20261220-120055_adrpin001_adr-count-pins-fail.md` (the instance that exposed the gap).

## Unresolved Questions
- Unknown: how noisy the scan is for a directory seed (`docs/10_adr` gives 34 ADR citations and 24 direct test candidates); a filter may be needed before it is usable as a gate.

## AI Implementation Instruction
Run the scan for two other directory seeds before writing the wording, and record the candidate counts. Keep the skill text short.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-122354
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`, `tools/scan_change_consumers.py`
