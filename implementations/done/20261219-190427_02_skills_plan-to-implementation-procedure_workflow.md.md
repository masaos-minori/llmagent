## Goal
Replace the restated exit-code handling in Step 3a by a reference, keeping the local command and the `--drift` step (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the freshness sentences of Step 3a. Out of scope: the `--drift` sentence and every other Step.

## Assumptions
- Plan Step 8b overlap judgment: the earlier Plans (ambiguous instructions, pointer lookups, Step 0 load scope) edit other lines of the same files; read the current text before editing.
- The exit codes were checked against `tools/check_evidence_freshness.py` at procedure time: 0 when no cited file changed, 1 when a file changed, is uncommitted, or is unrecorded, 2 on a failure.

## Design decisions
- Keep the local `check {plan_path}` command so the step is runnable on its own; move only the interpretation of the exit codes.

## Alternatives considered
N/A: no alternative adopted.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
Apply the replacement under Details, then re-read the edited text.

### Method
Exact-text replacement; `rg -n "re-verify only the files"` must return no line afterwards; measure the size.

### Details
In Step 3a, replace `Apply its unchanged-since skip: run `uv run python tools/check_evidence_freshness.py check {plan_path}`. Exit 0: nothing cited changed since the recorded `Evidence revision`; MUST NOT re-verify. Exit 1 (a re-verify signal, not a defect): re-verify only the files on its `changed:`, `uncommitted:`, `unrecorded:` lines. Exit 2 or a tool failure: verify all claims.` by `Apply its unchanged-since skip: run `uv run python tools/check_evidence_freshness.py check {plan_path}` and act on its exit code as `rules/ai-execution.md` Adversarial Verification (Base) states (exit 0: MUST NOT re-verify).` Keep the following `path:LINE` sentence unchanged.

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
- The restated handling is replaced by the reference.
- The `check` command and the `--drift` sentence remain.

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
- **Requirement ID**: `REQ-002` (Step 3a references the rule)
- **Source issue**: issues/20261219-180138_wfopt005_restatement-close-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184744_wfopt005_restatement-close-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190427
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
