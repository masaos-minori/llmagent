## Goal
Change the Required reading of `skills/issue-creator/SKILL.md` so `skills/DESIGN.md` and `rules/ai-execution.md` are loaded by section through the new tool, with the whole-file fallback (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two list items for `skills/DESIGN.md` and `rules/ai-execution.md` in the Required reading block.
- Not in scope: the other items (`templates/issue.md`, `rules/skill-runtime.md`, `rules/filename-collision.md`) and every other part of the file.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- The `issue-creator` workflow cites exactly the seven sections listed below (checked in Step 2 of the Plan), totaling 7651 B of the 31607 B of the two files.
- The file is 9431 B with 11049 B of headroom; the change adds about 300 B.
- The commands in backticks are not backticked `.md` paths, so `check_skills_references.py` does not scan them; a rename of either file makes the tool exit 2 loudly.
- The tool must exist first: this document runs after the tool document (seq 01).

## Design decisions
- Replace the two items by one sentence plus two command lines, keeping the section names readable in the sentence.

## Alternatives considered
Rejected: keeping the whole-file reads (the saving is the point) and listing only section names with no command (the AI would read whole files).

## Implementation
### Target file
`skills/issue-creator/SKILL.md`

### Procedure
1. Replace the three lines `- `skills/DESIGN.md` — Evidence labels, Confidence levels, No secrets in output,` / `  Avoid implementation-reference duplication, Docs content policy — remove` / `- `rules/ai-execution.md` — Sequential Target Processing (Base), Repository Tool Usage` with a list item `Sections only (one call per file; exit 1 means a heading is missing, then read the whole file):` followed by two nested items, the commands `uv run python tools/view_md_sections.py skills/DESIGN.md --section "### Evidence labels" --section "### Confidence levels" --section "### No secrets in output" --section "### Avoid implementation-reference duplication" --section "### Docs content policy — remove"` and `uv run python tools/view_md_sections.py rules/ai-execution.md --section "## Sequential Target Processing (Base)" --section "## Repository Tool Usage"`.
2. Leave the `templates/issue.md`, `rules/skill-runtime.md`, and `rules/filename-collision.md` items unchanged.

### Method
- One `Edit` call on the exact three-line old string; keep the list indentation of the block.

### Details
- Run both commands on the real files after the edit: they must exit 0 and print the seven sections.
- Measurement to record in the change description: `issue-creator` required reading before and after, with the two files at 31607 B whole and 7651 B by section (a saving of 23956 B).

## Compatibility considerations
Behavior of the skill is unchanged; only how two shared files are read changes, with a fallback.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/view_md_sections.py skills/DESIGN.md --section "### Evidence labels" --section "### Confidence levels" --section "### No secrets in output" --section "### Avoid implementation-reference duplication" --section "### Docs content policy — remove"` and the `rules/ai-execution.md` command (exit 0).
- `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py`.
- `uv run python tools/check_skill_size.py --headroom skills/issue-creator/SKILL.md` (below the limit).

## Completion criteria
- The Required reading loads the two files by section with the fallback, the commands run as written, and the checks pass.

## Out of Scope
- Other stages and other shared files; `rules/skill-runtime.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `skills/issue-creator/SKILL.md`; stale check clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261202-165447 | 20261202-165447 | shared end-of-run full suite 17419 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected); diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-004` (Required reading by section)
- **Source issue**: issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-155243_pipeaudit004_step0-section-scoped-load.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161730
- **Related target files**: `skills/issue-creator/SKILL.md`
