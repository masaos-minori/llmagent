## Goal

- Move the cycle-scope detail out of Step 4 into `skills/code-implementation/workflow-edge.md` (Plan
  `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 5, Phase 5): the escalation table, the
  database freshness rule, and the fallback behavior, so `workflow.md` stays within its 12 B headroom (`REQ-004`,
  AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 5: one new section in the existing edge file; the trigger pointer is added by row 4's document.

## Assumptions
- Measured at HEAD `1a78c38db`: 16,059 B against the default 20,480 B ceiling, headroom 4,421 B, and no row in
  `tools/check_skill_size_baseline.txt` for this file (Plan, Step 3a finding).
- The edge file is loaded only when its trigger holds, so the detail placed here costs nothing on a normal cycle
  (the pattern the baseline's stage notes record for the sibling skill).

## Design decisions
- The escalation table lives once, in this file, and the python-test-and-fix edge file points here rather than
  restating it, because a duplicated table drifts; this is how Plan D6's "move to the edge files" is read for the
  two skills (recorded as an interpretation of D6).
- The policy sentence itself stays in `workflow.md` Step 4 (row 4); only the decision detail moves here.

## Alternatives considered
- Keeping the table in `workflow.md` — rejected: 12 B of headroom, and the Plan routes growth to this file.
- Restating the table in both skills' edge files — rejected: two copies of one rule, which the size gate cannot
  protect from divergence (Plan D6).

## Implementation
### Target file
`skills/code-implementation/workflow-edge.md`

### Procedure
- Phase 5 of the Plan, second part.

### Method
- Add one section naming the tool as the source of the cycle scope, with the escalation table as the Plan states it:
  the blind-input directories and extensions, the spawned-interpreter path under `scripts/mcp_servers/`, and the
  unknown-path default to the filtered full suite.
- State the freshness rule with its default bound and the overridable option, and the fallback behavior including
  the 0-collected guard and the reason the tool prints.

### Details
- Keep the filter text identical to `rules/toolchain.md` section 6, so the edge file cannot state a filter the
  canonical command list does not have.
- Name the serial-run condition for the selection, because the Plan records xdist as verified only in the build path
  (Plan D4).

## Compatibility considerations
- `skills/code-implementation/SKILL.md` is not a target row; its load table already names this edge file.
- `skills/python-test-and-fix/workflow-edge.md` (row 7) points at this section rather than copying it.
- Documentation impact: N/A, no `docs/*.md` change.

## Security considerations
- N/A: instruction text only.

## Rollback considerations
- Remove the added section; the file returns to its measured size, and no baseline row exists for it.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow-edge.md` before and after,
  then `uv run python tools/check_skill_size.py` (T-004, AC-4).
- Manual read: the table matches the tool's implemented rules, verified against the tool's unit tests (T-001).

## Completion criteria
- The escalation table, freshness rule, and fallback behavior appear once, in this file, and the size gate passes
  (AC-4).

## Out of Scope
- The policy sentence in `workflow.md` (row 4), the python-test-and-fix side (rows 6 and 7), `rules/toolchain.md`
  section 6 (row 8), the baseline file (row 9), the tool (row 1), and the inventory row (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 5: the escalation, freshness, and fallback section | Pending | — | — | REQ-004 |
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
- **Requirement ID**: `REQ-004` (the cycle policy detail moved to the edge file)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `skills/code-implementation/workflow-edge.md`
