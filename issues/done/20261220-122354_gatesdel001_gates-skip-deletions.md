# run_validation_gates ignores deleted files although rules/tool-gates.md says removal triggers gates

## Priority
Medium

## Summary
`rules/tool-gates.md` says that adding or removing a file under `tools/` triggers the tool-description sync check, and that removing a skills, rules, or prompts file triggers the reference check. `tools/run_validation_gates.py` never sees a removal, because it asks git only for added, modified, renamed, and copied files. A deletion-only change reports "changed files: 0" and runs nothing. The outcome is a gate runner that selects gates for deletions as the rule table says.

## Background
- Fact: `tools/run_validation_gates.py:137` and `:138` use `--diff-filter=AMRC`, and the first version of the file (commit `92bd8c97d`, 2026-10-24) already had it.
- Fact: `rules/tool-gates.md:26` ("A file was added to or removed from `tools/`") and `:29` ("... added, edited, renamed, or removed") name removal as a trigger.
- Observed on 2026-12-20 (retirement of eight tools, commit `617594d1d`): after `git rm` of the scripts the fast gate printed "changed files: 0, No gates selected". The sync check that would have caught the stale description rows was run by hand. In that release unit the rows were removed in the same change, so no wrong result escaped; the next deletion-only change may not be so careful.

## Problem
A change that only deletes files gets no gate. The two gates the rule table names for deletion (tool descriptions sync, skills/rules reference check) are exactly the ones that catch dangling references to the deleted file. The tools that read `__CHANGED_FILES__` (for example `ruff`) must still not receive a path that no longer exists.

## Reason for Change
The runner and the rule table disagree, and the runner is the one the skills tell the executor to trust (`skills/code-implementation/workflow.md` Step 3e: run it once instead of the table by hand).

## Implementation Intent
Collect deleted paths as well, select gates with them (pattern matching), and expand `__CHANGED_FILES__` only with paths that exist. Report in the summary how many deleted paths were seen.

## Target Files or Areas
- `tools/run_validation_gates.py` (`_changed_files`, the `__CHANGED_FILES__` expansion, `select_gates`)
- `tests/tools/test_run_validation_gates.py`
- `rules/tool-gates.md` (only if the table's wording must change)

## Required Changes
- Include deletions (diff filter D) in the changed set used for gate selection.
- Pass only existing paths to gates that take file arguments; gates without arguments run as is.
- Print the number of deleted paths next to the changed-file count.
- Tests: a deletion-only change under `tools/` selects the sync check and no file-argument gate gets a deleted path; a deletion of a skills file selects the reference check.

## Constraints
- A rename already appears as a new path; do not double count it.
- Must not change the exit code rules or the gate vocabulary (`Pass`, `Fail`, `Not available`).
- The staged and unstaged union order stays as it is.

## Acceptance Criteria
- After `git rm` of a file under `tools/`, the fast gate selects the tool-description sync check.
- After `git rm` of a skills file, it selects the reference check.
- No gate receives a path that does not exist.
- Existing tests pass.

## Testing Expectations
- Unit tests as above, using a temporary git repository fixture if the module already has one.
- A manual run on a scratch clone with one deleted tool file (do not run it in the working repository).

## Documentation Impact
Possibly `rules/tool-gates.md` if the wording of the two rows changes; otherwise none.

## Out of Scope
- Adding new gates.
- The mapping defect in `propose_step_mapping.py` (issue `stepmap001`).

## Dependencies
- Related: `issues/20261220-122354_stepmap001_step-map-deletions.md`.

## Unresolved Questions
- Unknown: whether any gate pattern in the table is written so that a deleted path would select it wrongly (to be checked against all rows).

## AI Implementation Instruction
Read `_ALL_GATES` and every row's patterns before changing selection. Keep the change small and covered by tests.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-122354
- **Related target files**: `tools/run_validation_gates.py`, `tests/tools/test_run_validation_gates.py`, `rules/tool-gates.md`
