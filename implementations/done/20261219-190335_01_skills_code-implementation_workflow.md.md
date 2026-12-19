## Goal
Make Step 0 load the coding and toolchain rules only for a code-changing cycle and load `rules/workflow-lifecycle.md` by the four sections the workflow says apply (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the three Step 0 list entries for `rules/coding.md`, `rules/toolchain.md`, and `rules/workflow-lifecycle.md`, and the paragraph that holds the Python-skill condition. Out of scope: the other Step 0 entries and the text of the statement that `rules/workflow-lifecycle.md` applies only through Target Validation, Plan Amendment Approval Classes, and the Correction-and-Recheck Cycle Bound (it already matches).

## Assumptions
- Plan Step 8b overlap judgment: the earlier Plans on ambiguous instructions, pointer lookups, and (later) restatement edit other lines of the same file; read the current text before editing.
- The code-change condition of the Python skills is the right condition for the coding and toolchain rules: a documentation-only cycle (every changed file under `docs/`, `issues/`, `plans/`, `implementations/`) runs no linter, type checker, or test (Plan `UNK-02` was checked: the toolchain citations of Steps 3e, 4, and 6 lie in code-only branches).

## Design decisions
- Reuse the existing condition sentence (the complement of Step 4's documentation-only case) for the two rules, so one condition governs all code-change loads.
- Load the lifecycle sections with `tools/view_md_sections.py`, whose `--section` takes the full heading line.

## Alternatives considered
N/A: keep the whole-file load; rejected because the workflow itself says Archival Move and Plan Freeze rules do not apply (about 8.8 KB unused).

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
Edit the Step 0 list and the condition paragraph, then measure the file size for the baseline procedure.

### Method
Exact-text replacement; then trace one documentation-only cycle and one code cycle against the new Step 0 text, and `rg -n "rules/(coding|toolchain).md"` to confirm every citation lies after the end of Step 2 or in a code-only branch.

### Details
1. Remove the entries `rules/coding.md`, `rules/toolchain.md`, and `rules/workflow-lifecycle.md` from the unconditional list (three consecutive lines of the list at plan time).
2. Add one entry: `rules/workflow-lifecycle.md`, only the sections `## Global Safety Restrictions`, `## Target Validation (Step 1)`, `### Correction-and-Recheck Cycle Bound`, and `### Plan Amendment Approval Classes`, each read with `uv run python tools/view_md_sections.py rules/workflow-lifecycle.md --section "<full heading line>"`.
3. In the paragraph that starts `Code-change skills` (at plan time, six lines after the Step 0 list), extend it so that `rules/coding.md` and `rules/toolchain.md` load together with the three Python skills at the end of Step 2, under the same condition, and a documentation-only cycle loads none of them.

## Compatibility considerations
N/A: a documentation-only cycle reads fewer files; a code cycle loads the same files, later.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "rules/(coding|toolchain).md" skills/code-implementation/workflow.md skills/code-implementation/workflow-edge.md` shows each citation after the end of Step 2 or in a code-only branch.
- `uv run python tools/view_md_sections.py rules/workflow-lifecycle.md --section "<heading>"` exits 0 for the four headings.
- Hand trace of one documentation-only and one code cycle: every cited rule is loaded before its step.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/check_skill_size.py` exits 0 or reports only growth that the baseline procedure of this Plan clears.
- `uv run python tools/run_validation_gates.py` exits 0 after the baseline row is re-recorded.

## Completion criteria
- Step 0 no longer lists coding, toolchain, or the whole lifecycle file unconditionally.
- The four lifecycle sections and the conditional coding and toolchain load are stated.
- The measured size is recorded for the baseline procedure.

## Out of Scope
- The Step 0 tail changed by `wfload001`.
- Loading `rules/ai-execution.md` by section.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Step 0 entries and the condition paragraph | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Trace both cycle types, run the documentation checkers named in `rules/tool-gates.md`, and record the measured file size and Step 0 load before and after | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002` (conditional coding and toolchain load; section-scoped lifecycle load)
- **Source issue**: issues/20261219-180135_wfopt002_step0-load-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184618_wfopt002_step0-load-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190335
- **Related target files**: `skills/code-implementation/workflow.md`
