## Goal

- Rewrite Step 4 of `skills/code-implementation/workflow.md` (Plan
  `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 4, Phase 5) so the targeted-scope bullet
  names the new tool and the run-unit bullet states the cycle versus end-of-batch policy, with the detail moved to
  the edge file (`REQ-004`, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 4: two bullets in Step 4 plus one pointer line to the edge file; the file has 12 B of headroom, so the
  growth itself is not allowed to exceed it.

## Assumptions
- Measured at HEAD `1a78c38db`: 41,459 B, so the headroom is 12 B against the recorded baseline.
- The recorded row for `skills/code-implementation/workflow.md` is `tools/check_skill_size_baseline.txt:11`.
- The targeted-scope bullet is at `skills/code-implementation/workflow.md:399` and the run-unit bullet at `:413`,
  confirmed by re-reading at HEAD.
- The `basecmp001` plan the first pass named on this file is archived under `plans/done/`, so the size risk the Plan
  recorded for a shared edit is now only this Plan's own edit (Plan, Assumptions).

## Design decisions
- The policy sentence lives once here, in short form: cycle runs the selected tests plus the tool's scope decision,
  full suite at the end of a plan batch or release unit, and CI runs everything (Plan D6).
- The escalation table, the freshness rule, and the fallback text move to `skills/code-implementation/workflow-edge.md`
  (row 5), which is loaded only when its trigger holds.

## Alternatives considered
- Keeping the full rule text in `workflow.md` — rejected: 12 B of headroom cannot hold the table, and the plan's
  own risk row routes growth to the edge file.
- Restating the policy in `skills/code-implementation/SKILL.md` — rejected: SKILL.md is not a target row of this
  Plan, and the skill's summary line already points at `workflow.md`.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
- Phase 5 of the Plan, first part.

### Method
- Rewrite the targeted-scope bullet at `skills/code-implementation/workflow.md:399` to name the tool as the source
  of the scope decision, keeping the filter it applies.
- Rewrite the run-unit bullet at `:413` to state the cycle versus end-of-batch split.
- Add one short pointer line naming the edge file's section for the escalation, freshness, and fallback detail.

### Details
- Net growth must stay within the 12 B headroom: measure
  `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md` before and after, and
  shrink wording if the pointer line does not fit.
- The existing `-m` filter text in Step 4 stays as documented, so the rewrite replaces the mechanism, not the filter.

## Compatibility considerations
- `skills/code-implementation/SKILL.md` is not a target row; its Step 4 row in the load table and the edge-file
  trigger lines still resolve, because the edge file already exists.
- `skills/python-test-and-fix/workflow.md` carries the same policy in its Step 10 (row 6); the two statements must
  agree, and each lives once (Plan D6).
- Documentation impact: N/A, no `docs/*.md` change; the instruction files are edited directly.

## Security considerations
- N/A: instruction text only.

## Rollback considerations
- Revert the two bullets and the pointer line; the baseline row is re-recorded by row 9's document, so a revert
  returns the file to its recorded size.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md` before and after, then
  `uv run python tools/check_skill_size.py`: headroom non-negative, gate exits 0 (T-004, AC-4).
- Manual read: the two bullets agree with the tool's behavior and with `rules/toolchain.md` section 6 (row 8).

## Completion criteria
- Step 4 names the tool and states the cycle/end-of-batch policy once, and the size gate passes (AC-4).

## Out of Scope
- The edge-file content (row 5), the python-test-and-fix side (rows 6 and 7), `rules/toolchain.md` section 6 (row 8),
  the baseline file (row 9), the tool itself (row 1), and the inventory row (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 5: the two Step 4 bullets and the edge-file pointer | Pending | — | — | REQ-004 |
| 2 | Add or update tests per Validation plan | Pending | — | — | covered by the size gate |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | T-004 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | N/A |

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
- **Requirement ID**: `REQ-004` (the cycle and end-of-batch policy in the code-implementation skill)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `skills/code-implementation/workflow.md`
