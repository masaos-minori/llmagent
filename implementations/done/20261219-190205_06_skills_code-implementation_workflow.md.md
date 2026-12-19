## Goal
Replace the usage pointers and the `workflow-edge.md` pointers of `code-implementation` with forms that name a targeted read (`REQ-001`, `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the pointer sentences listed under Details. Out of scope: every trigger condition, section name, Step heading, and the Step 0 list.

## Assumptions
- Plan Step 8b overlap judgment: sequencing only; the sibling Plans edit other lines of this file and re-record its ceiling row after this Plan.
- The section-read command is named by this skill's `SKILL.md` (procedures 1 to 3 of this Plan), so a pointer may say `(read command: `SKILL.md`)`.
- Plan `UNK-02`: where `--help` lacks a fact that the `TOOL_DESCRIPTIONS.md` row carries, keep a one-line description in the pointer.

## Design decisions
- Change only the verb phrase: `load X and follow its "S" section` becomes `read the "S" section of X (read command: `SKILL.md`)`.
- Replace each usage pointer by the tool's `--help`.

## Alternatives considered
N/A: put the full command in every pointer; rejected for size.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
Apply the replacements under Details, then measure the file size for the baseline procedure.

### Method
For the edge pointers use one exact-text replacement per line (a regex over the single-line form is acceptable if each hit is reviewed); compare `rg -c "workflow-edge.md"` before and after to confirm no pointer was lost; run `view_md_sections.py` for each section name.

### Details
Usage pointers (lines 36 and 62 at plan time): replace `(usage: `tools/TOOL_DESCRIPTIONS.md`)` after `close-implementation` by `(usage: `--help`)`, and `(usage: `tools/TOOL_DESCRIPTIONS.md`; `--dry-run` first)` after the amend tool by `(usage: `--help`; `--dry-run` first)`.
Edge pointers in `skills/code-implementation/workflow.md` (lines 95, 99, 196, 552, 556, 574 at plan time): rewrite as for the other workflows; the last one wraps across lines. Line 25 is a table row that names `workflow-edge.md` Batch mode without a load verb; leave it. Two section names use a `##` heading (`Rollback on Failure`, `Final Report: full form`), which the read command accepts as written in the edge file.

## Compatibility considerations
N/A: wording only; trigger conditions are unchanged.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "TOOL_DESCRIPTIONS.md" skills/code-implementation/workflow.md` shows no usage pointer.
- `rg -n "load .skills/[a-z-]+/workflow-edge.md" skills/code-implementation/workflow.md` returns no line.
- `uv run python tools/view_md_sections.py <edge file> --section "<heading>"` exits 0 for every pointer's section.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/check_skill_size.py` exits 0 or reports only growth that the baseline procedure of this Plan clears.
- `uv run python tools/run_validation_gates.py` exits 0 after the baseline row is re-recorded.

## Completion criteria
- No usage pointer to `tools/TOOL_DESCRIPTIONS.md` remains.
- Every edge pointer names a targeted read and keeps its trigger and section.
- Every named section resolves.

## Out of Scope
- Any other line of the file, including Step 0 and the content of any edge section.
- Changes to `tools/find_tool.py`, `tools/view_md_sections.py`, or `tools/TOOL_DESCRIPTIONS.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the usage pointers and rewrite the edge pointers | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run the `view_md_sections.py` check per pointer and the documentation checkers named in `rules/tool-gates.md`; record the measured file size | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (usage pointers and edge pointers)
- **Source issue**: issues/20261219-180134_wfopt001_pointer-lookups.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184425_wfopt001_pointer-lookups.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190205
- **Related target files**: `skills/code-implementation/workflow.md`
