## Goal
- `REQ-006` (Step 4 text): replace the four-command prose of Step 4 by the finish command while keeping the rules it enforces, and make Step 4 shorter.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: Step 4 (about lines 373-466) only. Not in scope: Step 3a (wfimp007 edits it), `workflow-edge.md`, and other sections.

## Assumptions
- Run after the wfimp005 procedure for this file is implemented: its sentence naming `tools/propose_step_mapping.py` is in Step 4 and is kept.
- Compatible with the wfimp007 Plan (Step 3a) and the wfimp005 Plan (one sentence of the mapping paragraph). The file shrinks, so the baseline row is tightened in document 04.
- Rules that must survive (Plan `REQ-006`): every mapped step set before the move, an unclear step treated as unmapped and reported, `Plan Gap: no Implementation step modifies {path}` reported, `In Progress` versus `Completed` by newly generated versus already implemented, the `--step` (not `--description`) warning, the `Blocked` report when a row's outcome cannot be determined, and the by-hand checks that no tool reads.

## Design decisions
- Name the command once as the way to finish: `uv run python tools/finish_plan_procedures.py {plan_path} --prefix {prefix} [--proposal | --in-progress N,M --completed N,M] [--dry-run]`, state the order (acceptance check, Work Items Created rows, step statuses, archive), that it stops at the first failure and runs no later stage, and that `--proposal` refuses on an `uncertain` step or a gap.
- Remove the prose that only restates what the command does (the separate `append_plan_work_items.py --dry-run` and `--plan-coverage` invocation sentence, the `Record the generated documents in the Plan` how-to, and the `close-plan` mechanics) and point to `workflow-edge.md` "Step 4: append_plan_work_items.py" and "Step 4: manual verification" for a run without the tools.

## Alternatives considered
- N/A: a wording change that follows the new tool.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Record `wc -c` of the file as the before value.
2. Rewrite Step 4's verification, Execution Status, Work Items Created, and archive paragraphs as described; keep the headings `Step 4`, `Record the generated documents in the Plan` only if a citation elsewhere depends on it (`rg -n "Record the generated documents" skills rules prompts` first), and keep `Final report`.
3. Record `wc -c` again: it must be smaller than the before value. Report both for document 04.

### Method
- Read Step 4 in full first. Find every citation of a removed sentence or heading with `rg -n "Step 4" skills rules prompts templates tools` and `uv run python tools/check_skills_references.py` after the edit; keep a heading that something cites.
- The manual-path details stay available in `workflow-edge.md` (not edited here); if a removed rule is not stated there, keep its sentence in Step 4.

### Details
- Write the tool paths in backticks. Do not change Steps 0 to 3 or `Procedure-Specific Guidance`.
- If the new text cannot be shorter than before without dropping a rule listed in Assumptions, stop and report `Blocked`.

## Compatibility considerations
- Documentation only: the manual path is unchanged and still described in the edge file.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `wc -c` before and after; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py`; `rg -n "Step 4" skills rules prompts` shows no citation of a removed heading.

## Completion criteria
- `AC-7` of the Plan: Step 4 names the command and keeps the rules, and the file is smaller.

## Out of Scope
- The tool (01), the baseline row (04), the tool rows (05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite Step 4 and measure the size | Pending | — | — | Gated: plans/done/20261218-114701_wfimp005_step-mapping-proposal.md phase all - the --proposal option imports propose from tools/propose_step_mapping.py, which that Plan creates |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/done/20261218-114701_wfimp005_step-mapping-proposal.md phase all - the --proposal option imports propose from tools/propose_step_mapping.py, which that Plan creates |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261217-195117_wfimp006_single-finish-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114913_wfimp006_single-finish-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120651
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
