## Goal
Run `tools/check_plan_citations.py` at Step 3a, keep the freshness skip rule, state a fallback, and keep the file at or below its size ceiling (`REQ-001`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the tail of the first Step 3a paragraph and the "To revert a prior edit" paragraph of Step 3a.
- Not in scope: the rest of Step 3a, and every other step.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Baseline ceiling 33732 B equals the current size (headroom 0 B); the addition is paid for in the same step.
- The sentence `See `rules/ai-execution.md`, section "Tool Usage".` is removed: the unchanged-since skip that follows is part of Adversarial Verification (Base), not of Tool Usage, so the citation does not support the sentence it precedes.
- `rules/workflow-lifecycle.md` Plan-Document Correction Handling itself states that the Rollback Directive does not apply, so the parenthetical in the revert paragraph is redundant.
- The tool reads any Markdown file with backticked `path:LINE` citations; it prints nothing for a Plan without them (Plan unknown UNK-02), so the sentence says to run it for claims cited that way.

## Design decisions
- Insert the citation-tool sentence after "Exit 2 or a tool failure: verify all claims." so the freshness skip stays first and the tool is a second mechanical pass.

## Alternatives considered
Rejected: moving text to the edge file (Step 3a is a base-step rule used by every cycle) and raising the ceiling (ceilings only fall).

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Delete `See `rules/ai-execution.md`,` / `section "Tool Usage". ` (the two-line fragment before `Apply its unchanged-since skip:`), leaving `verifying each via `rg`/Read. Apply its unchanged-since skip: ...`.
2. After `Exit 2 or a tool failure: verify all claims.` add: `For claims cited as `path:LINE`, run `uv run python tools/check_plan_citations.py {plan_path}` first; it prints each cited line (without it, read the lines).`.
3. Replace the paragraph beginning `To revert a prior edit to `plans/{filename}.md`` (three lines) with: `To revert an edit to `plans/{filename}.md`, see `rules/workflow-lifecycle.md` Plan-Document Correction Handling and Step 3b (timestamp marker).`.
4. Delete `shifted line numbers, ` from the list of example causes if more offset is needed after measuring.

### Method
- `Edit` calls on exact strings; re-read Step 3a immediately before editing (the file has the second highest churn of the Plan's targets).
- Measure with `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md` before and after.

### Details
- Measured when the Plan was written: the removals save 58 B and 110 B, the addition costs 107 B net of the removed fragment, so the net change is about -25 B before the optional fourth item; the executor re-measures and keeps the size at or below 33732 B without touching the baseline file.
- Run the new command once on a real Plan (for example the Plan under `plans/done/` of this batch) and record that it prints the cited lines and exits 0 or reports a finding.

## Compatibility considerations
N/A: wording only; Step 3a's rules and the freshness skip are unchanged.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md` (at or below the ceiling).
- `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py`.
- `uv run python tools/check_plan_citations.py <a Plan with path:LINE citations>` (prints lines).

## Completion criteria
- Step 3a names the citation tool with a fallback, the freshness skip is intact, and the file is not larger than before.

## Out of Scope
- Step 3a's other paragraphs, the issue-to-plan workflow, and the tool's code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `skills/plan-to-implementation-procedure/workflow.md`; stale check clean |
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
- **Requirement ID**: `REQ-001`, `REQ-004` (citation tool wired into Step 3a; ceiling not exceeded)
- **Source issue**: issues/20261202-153147_pipeaudit003_tool-reference-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154928_pipeaudit003_tool-reference-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161627
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
