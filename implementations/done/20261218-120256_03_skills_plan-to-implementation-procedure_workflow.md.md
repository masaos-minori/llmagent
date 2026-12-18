## Goal
- `REQ-007` (Step 4 text): name `tools/propose_step_mapping.py` and its three verdicts in Step 4 of the workflow without making the file larger.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the mapping paragraph of Step 4 (about lines 408-428). Not in scope: Step 3a, the Step 4 move rules, the `workflow-edge.md` file, and any other section.

## Assumptions
- The file is at its ceiling (33891 B, headroom 0 B), so every added byte is paid for by a cut in the same paragraph; no rule sentence is removed.
- Compatible with the Plans for wfimp006 (rewrites Step 4's command sequence) and wfimp007 (edits Step 3a): different paragraphs. The wfimp006 Plan lands after this one and sets its own baseline value from the live size.

## Design decisions
- Add one sentence after "If you cannot tell whether a step modifies a file, treat it as unmapped and say so in the final report.": the tool proposes each step's verdict (`mapped`, `unmapped`, `uncertain`), prints the `set-step-status` command, and lists `Plan Gap candidate` paths; it writes nothing and an `uncertain` step is decided by the operator.
- Pay for it by shortening the closing sentence "This is separate from each generated document's own Execution Status table and from `code-implementation`'s later marking of the same row `Completed`; this Step's update reflects only what this cycle observed (procedure generated vs. already implemented)." to the same meaning in fewer words, and by trimming filler elsewhere in the paragraph if needed.

## Alternatives considered
- N/A: one sentence in an existing paragraph.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Record `wc -c skills/plan-to-implementation-procedure/workflow.md` (33891 B expected) as the before value.
2. Add the tool sentence and shorten the closing sentence as described; keep every rule sentence (mapped-only-when-it-modifies, companion maps to the code row's document, unclear step unmapped and reported, `In Progress` versus `Completed`, the Plan Gap sentence, the `set-step-status` command with `--step`, and the `Pending` stop).
3. Record `wc -c` again: it must not exceed the before value. Report both values for the baseline row (document 04).

### Method
- Locate the paragraph with `rg -n "A procedure document carries out" skills/plan-to-implementation-procedure/workflow.md`.
- Edit with exact-string replacements; check the result with `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md` (the baseline row still reads 33891 until document 04).

### Details
- Write the tool path in backticks. The paragraph already names `manage_workitem_stage.py set-step-status`; do not restate its options.
- If the sentence cannot fit without cutting a rule, stop and report `Blocked` with the byte counts instead of raising the baseline.

## Compatibility considerations
- Documentation only: the manual path of Step 4 is unchanged and the tool is an aid.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `wc -c` before and after; `uv run python tools/check_skill_size.py` (the pre-baseline-row run may report this file only if it grew); `uv run python tools/check_skills_references.py`; `uv run python tools/check_workitem_structure.py` is not applicable.

## Completion criteria
- `AC-7` of the Plan: Step 4 names the tool and its verdicts and the file is not larger than before.

## Out of Scope
- The baseline row (document 04), the tool rows (document 05), and the tool itself (document 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit Step 4 within the current size | Completed | 20261218-124426 | 20261218-124426 | Files: skills/plan-to-implementation-procedure/workflow.md; 33891 -> 33890 B |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261217-195116_wfimp005_step-mapping-proposal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114701_wfimp005_step-mapping-proposal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120256
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
