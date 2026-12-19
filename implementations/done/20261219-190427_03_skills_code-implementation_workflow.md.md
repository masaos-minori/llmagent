## Goal
Replace the Step 3a restatement by a reference and word Step 7 so `close-implementation` is the default and the batch path a named exception (`REQ-002`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the freshness sentences of Step 3a and the close-path bullet of Step 7. Out of scope: the `mv` prohibition of Step 7 (kept: this workflow states that the lifecycle Archival Move rules do not apply to it) and every other line.

## Assumptions
- Plan Step 8b overlap judgment: the earlier Plans (ambiguous instructions, pointer lookups, Step 0 load scope) edit other lines of the same files; read the current text before editing.
- The exit codes were checked against `tools/check_evidence_freshness.py` at procedure time: 0 when no cited file changed, 1 when a file changed, is uncommitted, or is unrecorded, 2 on a failure.

## Design decisions
- Name one default; keep every other path named so nothing is removed.
- Keep the Step 3a command local and move only the exit-code interpretation.

## Alternatives considered
N/A: no alternative adopted.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
Apply the replacement under Details, then re-read the edited text.

### Method
Exact-text replacement per sentence; `rg -n "re-verify only the files"` returns no line afterwards; confirm `close-implementation`, `close_procedures_batch.py`, and the direct `git mv` are all still named in Step 7.

### Details
1. In Step 3a, replace `Unchanged-since skip: run `uv run python tools/check_evidence_freshness.py check {procedure_path}`. Exit 0: nothing cited changed since the Source plan's recorded `Evidence revision`; MUST NOT re-verify. Exit 1 (a re-verify signal, not a defect): re-verify only the files on its `changed:`, `uncommitted:`, `unrecorded:` lines. Exit 2 or a tool failure: verify all claims.` by `Unchanged-since skip: run `uv run python tools/check_evidence_freshness.py check {procedure_path}` and act on its exit code as `rules/ai-execution.md` Adversarial Verification (Base) states (exit 0: MUST NOT re-verify).`
2. In Step 7, replace the bullet `Close each cycle with `close-implementation` and update the Plan as described under Plan Execution Status update below, or close and update the Plan in one verified call with `tools/close_procedures_batch.py` (same section).` by `Default: close each cycle with `close-implementation` and update the Plan as described under Plan Execution Status update below. A batch run closes through the path of `workflow-edge.md` Batch mode; `tools/close_procedures_batch.py` closes and updates the Plan in one verified call (same section).` Keep the direct `git mv` fallback bullet and its prohibition unchanged.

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
- Step 3a references the rule.
- Step 7 states the default and the batch exception and still names all three paths.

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
- **Requirement ID**: `REQ-002`, `REQ-004` (Step 3a reference; one default close path)
- **Source issue**: issues/20261219-180138_wfopt005_restatement-close-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184744_wfopt005_restatement-close-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190427
- **Related target files**: `skills/code-implementation/workflow.md`
