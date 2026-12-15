## Goal

- Update `tools/TOOL_DESCRIPTIONS.md` (Plan `plans/20261214-012117_ciparity001_ci-parity-full-run.md` row 5,
  Phase 4, second bullet) so both rows describing `run_validation_gates.py` state the `--ci-parity` option, its
  full-mode-only contract, the dropped marker filter, the measured cost, and that the default selection is
  unchanged (`REQ-004`, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 5 (shared table): the Inventory row at `tools/TOOL_DESCRIPTIONS.md:244` and the detail row at `:406`.
- No new row, no tool added or removed; the `_validation_gate_*` shared-base rows at `:99-104` are read, not
  edited.

## Assumptions
- The file is not a covered instruction file for the size gate, so no baseline row applies
  (`tools/check_skill_size.py` covers `skills/**`, `rules/*.md`, `prompts/*.md`, `templates/*.md`, `routing.md`,
  `AGENTS.md`, `CLAUDE.md`), and only the inventory-sync parse gate applies (Plan, Predictable fallout check).
- Churn 150 commits in 30 days at HEAD `1a78c38db`; single author (Plan, Affected areas).
- The same file is a target row of `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`, which adds a
  row for its new tool; this document edits only the two existing rows, so the overlap is compatible (Plan,
  Assumptions).

## Design decisions
- The rows describe behavior as the tool implements it, so the wording must keep the two facts separate: the default
  selection is unchanged, and the CI-parity selection exists only under the option in full mode (Plan, Phase 4).
- The cost is stated as a measured figure with the host dependence, matching `rules/toolchain.md` section 7 (Plan,
  UNK-02).

## Alternatives considered
- Adding a new row for the option — rejected: the checker compares the row set with `tools/*.py`, and no tool is
  added, so a new row would read as a new tool (Plan, Validation plan).
- Recording the cost only in the detail row — rejected: the Inventory row is where the selection behavior is
  stated, and the two rows must agree (Plan, Phase 4).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Phase 4 of the Plan, second bullet.

### Method
- Extend the Inventory row at `tools/TOOL_DESCRIPTIONS.md:244` with the option, its full-mode-only requirement, and
  the fact that the default changed-file selection is unchanged.
- Extend the detail row at `:406` with the dropped marker filter, the single `tests/` command under the option, and
  the measured cost.

### Details
- Keep both rows single-line table cells, so the checker's row parser still reads them; no pipe characters inside
  the cells.
- Do not name the second gate command as removed in the default mode: the boundary command still runs in the default
  full run, and is dropped only under the option (Plan D3).

## Compatibility considerations
- `tools/check_tool_descriptions_sync.py` compares this file's row set with `tools/*.py` and the tool references in
  CI and hook configuration; only prose changes here, so the gate passes without a new row (AC-4).
- `docs/00_index.md` maps the `tools/` task scope to this file, so it is the documentation record for the tool;
  no `docs/*.md` file changes (Plan, Documentation Impact).
- The sibling Plan's row for `select_cycle_tests.py` is its own row; the two edits are applied one after the other
  with `uv run python tools/check_tool_descriptions_sync.py` re-run after each (Plan, Assumptions).

## Security considerations
- N/A: documentation text only.

## Rollback considerations
- Revert the two rows; the tool's behavior is unchanged by this document, and the inventory gate returns to HEAD.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 (T-006, AC-4).
- `uv run python tools/run_validation_gates.py` selects the inventory gate for the changed file and passes (AC-5).
- Manual check recorded in Notes: the two rows agree with the tool's help text and with `rules/toolchain.md`
  section 7 as written by row 4's document (AC-4).

## Completion criteria
- Both rows state the option, its full-mode-only contract, the dropped filter, the cost, and the unchanged default
  selection, and the inventory gate is green (AC-4).

## Out of Scope
- The tool's implementation (rows 1 and 2), the test nodes (row 3), `rules/toolchain.md` section 7 (row 4).
- `tools/TOOL_DESCRIPTIONS.md` rows for `select_cycle_tests.py` and `check_tool_descriptions_sync.py`, which belong
  to `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 4: the two `run_validation_gates.py` rows | Completed | 20261215-113607 | 20261215-113607 | REQ-004 both rows extended, no new row and no tool added or removed. The Inventory row at :244 gained the option, the full-mode-only requirement with the exit 2 usage error, that under the option the pytest gate runs the CI single tests/ command without the marker filter and with the second boundary command dropped while every other gate is the table itself, that the default changed-file selection is unchanged, and that the header prints full (ci-parity) as the label rather than the selection key. The detail row at :406 gained the same facts plus the measured cost, and the cost sentence is placed at the end of the row so no existing sentence was rewritten. Both cells stay single-line table cells with no pipe character inside; 2,542 B and 3,078 B |
| 2 | Add or update tests per Validation plan | N/A | 20261215-113607 | — | covered by the inventory gate no test node is added: the file is documentation and the procedure records the validation as covered by the inventory gate; the existing nodes of tests/tools/test_check_tool_descriptions_sync.py pass, 9 passed with -p no:randomly |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-113607 | 20261215-113607 | T-006 check_tool_descriptions_sync exits 0 with no finding, and run_validation_gates selects the documentation gates for the changed file and passes. Manual check: the two rows agree with the tool help text at tools/run_validation_gates.py:460-465 and the module docstring at :22-24, with adapt_ci_parity at tools/_validation_gate_toolchain.py:183-205 for the token retention and the dropped second command, and with rules/toolchain.md section 7 as written by procedure 20261214-191428_04, including the host- and day-dependent cost figures recorded there |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261215-113607 | — | this document is the record this file is the documentation record for the tools task scope per docs/00_index.md, so no docs/*.md change; the rows themselves are the record |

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
- **Requirement ID**: `REQ-004` (the records for the opt-in run)
- **Source issue**: `issues/20261213-172913_ciparity001_ci-parity-full-run.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-012117_ciparity001_ci-parity-full-run.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191428
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
