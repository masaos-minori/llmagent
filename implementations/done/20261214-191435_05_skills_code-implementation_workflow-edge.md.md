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
| 1 | Phase 5: the escalation, freshness, and fallback section | Completed | — | — | REQ-004 verified at HEAD a132c924c: 16,059 B against the default 20,480 B ceiling, headroom 4,421 B, and no row in tools/check_skill_size_baseline.txt for this file. Finding: the Compatibility claim that SKILL.md's load table names this edge file is wrong — SKILL.md names only workflow.md and templates/implementation-procedure.md; the edge file is loaded by the trigger written in workflow.md, and row 4's pointer line is that trigger. No change, because SKILL.md is not a target row. Deviations: the section is named Cycle scope, the heading row 4's pointer names, and the plan's blind-set wording for pyproject.toml and uv.lock was corrected to the implemented rules (pyproject.toml by the .toml extension, uv.lock by the unrecognized-path default); the section does not name Step 4 with a file path, so the heading-cycle gate cannot build a cross-file cycle. |
| 2 | Add or update tests per Validation plan | N/A | — | — | covered by the size gate no test node owns instruction text; the Validation plan assigns the size gate as the checker, and the tool's unit tests are the read check for the table |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | T-004 headroom before 4,421 B, after 2,099 B (2,322 B added), check_skill_size.py exit 0; run_validation_gates.py exit 0 with check_skills_references, check_skills_heading_cycles, check_skill_size, and the three ADR gates passing. Manual read against tools/select_cycle_tests.py: filter string matches MARKER_FILTER, age bound DEFAULT_MAX_AGE_HOURS 24.0, BLIND_DIRS and BLIND_SUFFIXES as listed, SPAWNED_DIR scripts/mcp_servers, TRACKED_PYTHON_DIRS scripts/tests/tools, serial selection run with --testmon-forceselect, guard detection from the empty-collection summary line, exit codes 0/1/2. tests/tools/test_select_cycle_tests.py 21 nodes pass (T-001). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
