## Goal
Apply the same loading change to step 0 of the card (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: step 0 of the Order list. Out of scope: every other card line; the card must stay under 4608 B.

## Assumptions
- Plan Step 8b overlap judgment: this card is targeted by this Plan only.
- The workflow wins over the card on any difference, so the card repeats only the command-level summary.

## Design decisions
- Replace the unconditional list of coding, toolchain, and lifecycle files by the short form: the lifecycle sections named in `workflow.md` Step 0, and coding and toolchain at the end of Step 2 for a code change only.

## Alternatives considered
N/A: leave the card unchanged; rejected because `check_skills_references.py` does not catch the drift and the card is read first.

## Implementation
### Target file
`skills/code-implementation/quickref.md`

### Procedure
Edit step 0 of the Order list and measure the card size.

### Method
Exact-text replacement; `wc -c`; `uv run python tools/check_skills_references.py` (rules `card-too-large`, `card-unknown-tool`).

### Details
Step 0 currently reads `Load once per session: `routing.md`, `rules/coding.md`, `rules/toolchain.md`, `rules/workflow-lifecycle.md`, `rules/ai-execution.md`, ...`. Rewrite it to: `routing.md`, `rules/ai-execution.md`, the four `rules/workflow-lifecycle.md` sections of Step 0, the two templates, `SKILL.md`, this card; and `rules/coding.md`, `rules/toolchain.md`, and the Python skills at the end of Step 2, only for a code change.

## Compatibility considerations
N/A: a card is a navigation aid, not a rule source.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `wc -c skills/code-implementation/quickref.md` is at most 4608.
- `uv run python tools/check_skills_references.py` reports no `card-too-large` or `card-unknown-tool`.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria
- The card's step 0 matches the workflow's Step 0.
- The card is within its size cap.

## Out of Scope
- Other card lines.
- The workflow text (procedure 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite step 0 of the card | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` and confirm the card size | Completed | 20261219-191656 | 20261219-191656 | full suite 20169 passed 1 skipped (select_cycle_tests, filtered, -n logical); diff-cover N/A: no scripts/ file changed; run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002` (same change on the card)
- **Source issue**: issues/20261219-180135_wfopt002_step0-load-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-184618_wfopt002_step0-load-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190335
- **Related target files**: `skills/code-implementation/quickref.md`
