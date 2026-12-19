## Goal
Name, beside the existing Step-read command, the command that reads one `workflow-edge.md` section of `plan-to-implementation-procedure` (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: one sentence added to the loading paragraph. Out of scope: the rest of the file; the workflow pointers, which the workflow procedure of this Plan rewrites.

## Assumptions
- Plan Step 8b overlap judgment: this file is targeted by this Plan only.
- `tools/view_md_sections.py` takes the full heading line in `--section`; the edge headings are `###` except `## Rollback on Failure` and `## Final Report: full form` in the code-implementation edge file (checked in Plan Step 3).

## Design decisions
- Add the sentence where the Step-read command already is, so the command is stated once per skill, in a file that is not size-baselined and is read at Step 0 of every cycle.

## Alternatives considered
N/A: repeat the command in every workflow pointer; rejected because it adds bytes to three 0 B-headroom workflows.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/SKILL.md`

### Procedure
Append the sentence below to the loading paragraph (line 39 at plan time), after the clause ending `(the exact heading of the Step).`

### Method
Locate the paragraph with `rg -n "view_md_sections" skills/plan-to-implementation-procedure/SKILL.md`, insert by exact replacement, and run the command once with one edge heading to confirm it resolves.

### Details
Insert: `Read a `workflow-edge.md` section the same way, with `--section` set to its full heading line (`### ...`, or `## ...` where the edge file uses it).` Then run `uv run python tools/view_md_sections.py skills/plan-to-implementation-procedure/workflow-edge.md --section "<one heading of that file>"` and confirm exit 0 and the section text.

## Compatibility considerations
N/A: one sentence added; no rule changes.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "workflow-edge.md. section" skills/plan-to-implementation-procedure/SKILL.md` shows the new sentence.
- The section-read command exits 0 for one heading of the edge file.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/run_validation_gates.py` exits 0 after the baseline row is re-recorded.

## Completion criteria
- The loading paragraph names the edge-section read command and the full-heading-line rule.
- The command resolves against one edge heading.

## Out of Scope
- Any other line of the file, including Step 0 and the content of any edge section.
- Changes to `tools/find_tool.py`, `tools/view_md_sections.py`, or `tools/TOOL_DESCRIPTIONS.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the edge-section read sentence to the loading paragraph | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run the command once and the documentation checkers named in `rules/tool-gates.md` | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-002` (name the edge-section read command)
- **Source issue**: issues/20261219-180134_wfopt001_pointer-lookups.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184425_wfopt001_pointer-lookups.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190205
- **Related target files**: `skills/plan-to-implementation-procedure/SKILL.md`
