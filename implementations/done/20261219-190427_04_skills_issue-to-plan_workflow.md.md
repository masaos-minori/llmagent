## Goal
Drop the restated prohibition list from the direct-command bullet of Step 10 (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the `Direct command (fallback)` bullet. Out of scope: the rule that the direct command skips the `Frozen` check (it is in the previous bullet) and every other line.

## Assumptions
- Plan Step 8b overlap judgment: the earlier Plans (ambiguous instructions, pointer lookups, Step 0 load scope) edit other lines of the same files; read the current text before editing.
- The exit codes were checked against `tools/check_evidence_freshness.py` at procedure time: 0 when no cited file changed, 1 when a file changed, is uncommitted, or is unrecorded, 2 on a failure.

## Design decisions
- Step 10 already applies `rules/workflow-lifecycle.md` Archival Move by reference at its start, so the bullet keeps only the command and a pointer.

## Alternatives considered
N/A: no alternative adopted.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
Apply the replacement under Details, then re-read the edited text.

### Method
Exact-text replacement (the sentence wraps across lines); confirm Step 10 still cites Archival Move and still says the direct command skips the `Frozen` check.

### Details
Replace `Direct command (fallback): `git mv issues/{filename}.md issues/done/{filename}.md`. No `mv`, `cp` + `rm`, file-copy APIs, or other method.` by `Direct command (fallback): `git mv issues/{filename}.md issues/done/{filename}.md` (prohibitions: `rules/workflow-lifecycle.md` Archival Move).` The text spans three lines near the end of Step 10.

## Compatibility considerations
N/A: wording moves; no behavior changes.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/check_skill_size.py` exits 0 or reports only changes that the baseline procedure of this Plan clears.
- `uv run python tools/run_validation_gates.py` exits 0 after the baseline rows are re-recorded.

## Completion criteria
- The bullet no longer lists `mv`, `cp` plus `rm`, or file-copy APIs and refers to Archival Move.
- The `Frozen`-check statement is unchanged.

## Out of Scope
- Any line of the file outside the sentences named under Details.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the replacement | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` and record the measured file size | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-003` (Step 10 relies on the Archival Move reference)
- **Source issue**: issues/20261219-180138_wfopt005_restatement-close-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184744_wfopt005_restatement-close-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190427
- **Related target files**: `skills/issue-to-plan/workflow.md`
