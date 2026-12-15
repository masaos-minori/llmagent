## Goal

- Add the inventory row for `tools/select_cycle_tests.py` to `tools/TOOL_DESCRIPTIONS.md` (Plan
  `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 3, Phase 3), so the inventory-sync gate
  reads a row that matches the tool's parser (`REQ-006`, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 3: one new Index row for a new public tool; no other row is edited.
- The tool itself is row 1; its companion test module is covered by row 1's document.

## Assumptions
- The checker compares the row set with `tools/*.py` and the tool references in CI and hook configuration, so the
  row must name the file exactly as it exists (`REQ-006`, AC-6).
- The file is not a covered instruction file for the size gate, so only the inventory gate applies (Plan,
  Predictable fallout check).
- Churn 150 commits in 30 days at HEAD `1a78c38db`, single author (Plan, Affected areas).

## Design decisions
- One row, in the block that holds the validation-runner tools next to `run_tests_isolated.py` at
  `tools/TOOL_DESCRIPTIONS.md:246`, because the tool decides a test scope and then runs the chosen command.
- The row states the option set the parser defines, not the internal decision functions, because the Plan's expected
  outcome is that the row matches the parser exactly.

## Alternatives considered
- Placing the row in the Work item block — rejected: the tool runs pytest rather than reporting, so the
  validation-runner category is the one its behavior matches (Plan, Validation plan).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Phase 3 of the Plan.

### Method
- Add one Index row naming `tools/select_cycle_tests.py` with its category and a one-cell purpose: the cycle-time
  scope decision, the escalation table, the database freshness rule, the 0-collected guard, and the delegation.
- State the option names as the parser defines them, including the age bound and the dry-run print.

### Details
- Keep the row as a single table row with no pipe characters inside the cells, so the checker's row parser reads it.
- Do not state anything the tool does not do: it never rebuilds the main checkout's database as a side effect, and
  the selection run is serial (Plan D4).

## Compatibility considerations
- The tool's name is a naming-rule subject: `select` is not in `ALLOWED_VERBS` at
  `tools/check_tool_descriptions_sync.py:46-53`, so the plan amended row 10 to add the verb; the inventory gate
  passes only after both rows are implemented.
- `docs/00_index.md` maps the `tools/` task scope to this file, so no `docs/*.md` change applies (Plan,
  Documentation Impact).
- The two rows this Plan's overlap finding names belong to the sibling Plan for `run_validation_gates.py`; they are
  read, not edited here.

## Security considerations
- N/A: documentation text only.

## Rollback considerations
- Remove the row; the tool-lifecycle rule in this file makes `git revert` the restore path for the tool and its row
  together.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 after both the tool file and the verb amendment
  exist (T-004, AC-6).
- Manual check recorded in Notes: the row's option names match the tool's help output.

## Completion criteria
- The tool has exactly one row, the row matches the parser, and the inventory gate is green (AC-6).

## Out of Scope
- The tool implementation and its tests (row 1 and row 2), the instruction files (rows 4 to 7),
  `rules/toolchain.md` section 6 (row 8), the size baseline (row 9), and the verb allow-list (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 3: the new Index row | Completed | — | — | REQ-006 one Index row, in the validation-runner block; the anchor row cited at :246 held run_tests_isolated.py before the insertion, and the new row landed at :247 as its alphabetical successor in that block. The row names the parser options (--base default HEAD, --max-age-hours default 24, --dry-run) and states no behavior the tool does not have: the decision path never writes the database and the selection run is serial |
| 2 | Add or update tests per Validation plan | Completed | — | — | covered by the inventory gate the inventory gate is green on the combined state: row 1's tool file, this row, and row 10's verb all present; the row's option names match the tool's --help output (manual check recorded here) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | T-004 documentation-only change: the inventory gate is the applicable checker and exits 0; check_skill_size.py reports no new violation, so no size row is needed for this file |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | this document is the record |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The tool's first verb is not in the checker's allow-list, so the gate fails until row 10 is implemented | Yes (owner confirmed, 2026-12-14) | 2026-12-14 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (the tool's inventory row)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
