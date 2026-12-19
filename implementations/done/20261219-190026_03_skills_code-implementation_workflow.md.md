## Goal
Replace the "where practical" link check of Step 6 with the named checker and the residual manual scope (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the one bullet `Edited relative links are valid where practical.`. Out of scope: Step 7 (the `--stage-only` statement stays), the Step 0 load list, and the Step 3a freshness sentences owned by sibling Plans.

## Assumptions
- `rules/tool-gates.md` assigns `docs/*.md` link reachability to `tools/check_docs_structure.py`, so the residual manual scope is links in edited files outside `docs/` (Plan `UNK-03`).
- Plan Step 8b overlap judgment: sequencing only; this bullet is disjoint from the lines the sibling Plans edit.

## Design decisions
- Name the checker once, in the bullet, and state the manual residual in the same sentence.
- Do not add a new requirement beyond what the checker already enforces.

## Alternatives considered
N/A: delete the bullet; rejected because links outside `docs/` are not covered by the checker.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
Replace the single bullet and measure the file size.

### Method
Locate with `rg -n "where practical" skills/code-implementation/workflow.md`; edit by exact replacement; `wc -c` afterwards.

### Details
Replace `- Edited relative links are valid where practical.` by `- Edited relative links outside `docs/` resolve (`tools/check_docs_structure.py` covers `docs/`).` The line is 467 at plan time. The file grows by about 40 B; the ceiling row is re-recorded by the baseline procedure of this Plan.

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "where practical" skills/code-implementation/workflow.md` returns no line.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` report no issues.
- `uv run python tools/check_skill_size.py` reports the growth against the recorded row; it is cleared by the baseline procedure.
- `uv run python tools/run_validation_gates.py` exits 0 after the baseline row is re-recorded.

## Completion criteria
- The bullet names `tools/check_docs_structure.py` and states the manual residual.
- No other line of the file changed.
- The measured size is recorded for the baseline procedure.

## Out of Scope
- The Step 0 loads and Step 7 wording owned by sibling Plans.
- Adding a link checker for files outside `docs/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the "where practical" bullet in Step 6 | Completed | 20261219-191656 | 20261219-191656 | Edited in the 2026-12-19 batch run (uncommitted); see the commit for the file list. |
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
- **Requirement ID**: `REQ-003` (replace the "where practical" link check)
- **Source issue**: issues/20261219-180136_wfopt003_ambiguous-instructions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-183938_wfopt003_ambiguous-instructions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-190026
- **Related target files**: `skills/code-implementation/workflow.md`
