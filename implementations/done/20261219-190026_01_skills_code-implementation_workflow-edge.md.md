## Goal
Remove the stale no-op `--stage-only` instruction from the Batch mode text so that no batch-close sentence pairs it with a tool that rejects it (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the three mentions of the flag in this file (Batch mode plan batch, Batch mode release unit, and the Rollback on Failure sentence). Out of scope: `skills/code-implementation/workflow.md` Step 7, which already says the flag is a no-op.

## Assumptions
- Plan Step 8b overlap judgment: this file is targeted by this Plan only; the sibling Plans edit other files or other lines of `skills/code-implementation/workflow.md`.
- Staging is the default of `close-implementation`, so dropping the flag does not change behavior (`tools/_workitem_stage_parser.py` accepts it as a no-op).

## Design decisions
- Drop the flag instead of explaining it a third time; Step 7 of `skills/code-implementation/workflow.md` is the single place that mentions it.
- Keep the `tools/close_procedures_batch.py` parenthesis, but state that it takes no staging flag.

## Alternatives considered
N/A: keep the flag and add a note; rejected because Step 7 already says it is a no-op.

## Implementation
### Target file
`skills/code-implementation/workflow-edge.md`

### Procedure
Edit the three sentences listed under Details, touching no other line of the file.

### Method
Use exact-text replacement and re-read each edited sentence; run `uv run python tools/close_procedures_batch.py --help` and `uv run python tools/manage_workitem_stage.py close-implementation --help` to confirm which command lists the flag.

### Details
1. In Batch mode (plan batch), replace `then run Step 7 for every completed member with `--stage-only` (`tools/close_procedures_batch.py` archives only members whose rows are `Completed`)` by `then run Step 7 for every completed member (`tools/close_procedures_batch.py` takes no staging flag and archives only members whose rows are `Completed`)`.
2. In Batch mode (release unit), replace `run Step 7 for every member with `--stage-only`, then` by `run Step 7 for every member, then`.
3. In Rollback on Failure, replace `(Step 7's `--stage-only`)` by `(Step 7 stages the rename and commits nothing)`.
The line numbers at plan time were 43, 85, and 189; locate each by its text.

## Compatibility considerations
N/A: wording only; the command behavior is unchanged.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n -- "--stage-only" skills/code-implementation/workflow-edge.md` returns no line.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/check_skill_size.py` exits 0 (the file is gated by the 20480 B limit, not a ceiling row).
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria
- No mention of `--stage-only` remains in this file.
- The batch-close sentence states that `tools/close_procedures_batch.py` takes no staging flag.
- Only this file changed in this procedure.

## Out of Scope
- The same wording in `skills/code-implementation/workflow.md` (none exists besides the Step 7 statement).
- Any change to a tool option.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the three `--stage-only` mentions in the Batch mode and Rollback on Failure text | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (`check_skills_references.py`, `check_skills_heading_cycles.py`, `check_skill_size.py`, `run_validation_gates.py`) | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-001` (remove the no-op `--stage-only` from the batch-close text)
- **Source issue**: issues/20261219-180136_wfopt003_ambiguous-instructions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-183938_wfopt003_ambiguous-instructions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190026
- **Related target files**: `skills/code-implementation/workflow-edge.md`
