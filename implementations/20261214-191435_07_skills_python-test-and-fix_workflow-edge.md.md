## Goal

- Create `skills/python-test-and-fix/workflow-edge.md` (new), the edge file this skill lacks, holding the Step 10
  testmon notes moved out of `workflow.md` (Plan `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
  row 7, Phase 6), so `workflow.md` can come to at or below its baseline (`REQ-004`, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 7: the new file and its one section; the pointer line that loads it is added by row 6's document.
- The same pattern as `skills/code-implementation/workflow-edge.md`, which row 5's document fills with the
  escalation table.

## Assumptions
- Measured at HEAD `1a78c38db`: `ls skills/python-test-and-fix/` shows only `SKILL.md` and `workflow.md`; a new
  covered file gets the default 20,480 B ceiling and no baseline row at creation (Plan, Predictable fallout check;
  the baseline rows for the moved-from files are re-recorded by row 9).
- The notes being moved are the plain-`--testmon` fact and the select-option distinction at
  `skills/python-test-and-fix/workflow.md:318-321`, confirmed by re-reading at HEAD.
- `skills/python-test-and-fix/SKILL.md` is not a target row, so the pointer line in `workflow.md` Step 10 added by
  row 6 is the load path for this file; no SKILL.md load-table row is edited.

## Design decisions
- The policy sentence lives once in `workflow.md` (row 6), and only the decision detail lives here, matching how
  Plan D6 routes growth to the edge files.
- The escalation table lives once, in `skills/code-implementation/workflow-edge.md` (row 5), and this file points
  there rather than restating it; this is the recorded interpretation of Plan D6 for the two skills, since two
  copies of one table drift.
- The plain-`--testmon` fact stays available through this file, because it is the rule that prevents a selection
  run from silently running every test.

## Alternatives considered
- Keeping the notes in `workflow.md` and shortening elsewhere — rejected: the file is at its baseline with 0 B of
  headroom, and the Plan's size analysis routes the detail out (Plan, row 6).
- Restating the escalation table here — rejected: two sources for one rule, which the size gate cannot protect
  from divergence (Plan D6).

## Implementation
### Target file
`skills/python-test-and-fix/workflow-edge.md` (new)

### Procedure
- Phase 6 of the Plan, second part.

### Method
- Create the file with one section carrying the moved testmon notes: the plain-`--testmon` deactivation fact, the
  select-option distinction, and the pairing rule with the `-m` filter.
- Point at the code-implementation edge file's cycle-scope section for the escalation table, freshness rule, and
  fallback, instead of copying them.

### Details
- Keep the filter text identical to `rules/toolchain.md` section 6, so the edge file cannot state a filter the
  canonical command list does not have.
- The section must name the tool as the source of the cycle scope, matching row 6's rewrite of Step 10.

## Compatibility considerations
- `skills/python-test-and-fix/SKILL.md` summarizes Step 10 and points at `workflow.md`; its summary line must
  remain true after the move, and it is not modified here.
- The size gate covers this file at the default ceiling; row 9's document re-records the baselines of the files
  this move affects.
- Documentation impact: N/A, no `docs/*.md` change.

## Security considerations
- N/A: instruction text only.

## Rollback considerations
- Remove the file; `workflow.md` returns to its recorded baseline through the revert of row 6's rewrite, and the
  gate stops covering a file that no longer exists.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/python-test-and-fix/workflow-edge.md` after creation,
  then `uv run python tools/check_skill_size.py`: headroom non-negative, gate exits 0 (T-004, AC-4).
- Manual read: the notes read identically to what row 6's document removed from Step 10, and the pointer to the
  code-implementation section resolves.

## Completion criteria
- The moved notes appear once, in this file, `workflow.md` is at or below its baseline, and the size gate passes
  (AC-4).

## Out of Scope
- The Step 10 rewrite and the pointer line (row 6), the code-implementation side (rows 4 and 5),
  `rules/toolchain.md` section 6 (row 8), the baseline file (row 9), `skills/python-test-and-fix/SKILL.md`, the
  tool (row 1), and the inventory row (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 6: the new edge file with the moved notes | Pending | — | — | REQ-004 |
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
- **Requirement ID**: `REQ-004` (the policy statement and the moved detail in the python-test-and-fix skill)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `skills/python-test-and-fix/workflow-edge.md`
