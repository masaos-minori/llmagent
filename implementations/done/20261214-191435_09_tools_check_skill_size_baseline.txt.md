## Goal

- Re-record the two skill baselines in `tools/check_skill_size_baseline.txt` after the text moves of rows 4, 6, and
  7 (Plan `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 9, Phase 6), and add the stage note
  in the file's own format (`REQ-004`, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 9: two baseline rows and one stage note; no other row changes.

## Assumptions
- Measured at HEAD `1a78c38db`: both recorded rows move with the text, so both must be re-recorded after their
  edits land.
- The recorded row for `skills/code-implementation/workflow.md` is `tools/check_skill_size_baseline.txt:11`, at
  41,471 B.
- The recorded row for `skills/python-test-and-fix/workflow.md` is `tools/check_skill_size_baseline.txt:30`, at
  27,812 B.
- The file records stage moves with before-and-after byte counts in comment lines, as its header shows; the new note
  follows that format.
- The new `skills/python-test-and-fix/workflow-edge.md` gets no baseline row, because it is below the default
  ceiling at creation (Plan, Predictable fallout check).

## Design decisions
- Re-record only after the moves land, because the recorded size is the post-move figure the gate compares against;
  a premature recording would pin a size the file no longer has.
- The stage note names the plan id and the date, matching the existing notes' style.

## Alternatives considered
- Leaving the baselines and letting the gate read them as regressions — rejected: growth past a recorded size fails
  as a regression, and the plan's own size analysis expects the recorded figures to move with the text (Plan,
  Validation plan).
- Adding a baseline row for the new edge file — rejected: the file is under the default ceiling, and baselining a
  file that does not need it pins a number for no reason (Plan, row 9 evidence).

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
- Phase 6 of the Plan, last part, executed after rows 4, 6, and 7.

### Method
- Replace the size on the two named rows with the post-move measurements, and add one stage-note comment line
  recording the before-and-after figures for both moves.

### Details
- Measure both files with `uv run python tools/check_skill_size.py --headroom` at the moment of recording, so the
  recorded numbers match the gate's own measurement.
- Keep the file's tab-separated row format so the gate's parser still reads the rows.

## Compatibility considerations
- `tests/tools/test_check_skill_size.py` is the companion row for this file in the Plan's target table and covers
  the baseline parse and the regression rule; no test change is expected.
- The two skills' load tables and SKILL.md files are not target rows.
- Documentation impact: N/A, no `docs/*.md` change.

## Security considerations
- N/A: a measurement record file.

## Rollback considerations
- Revert the file; the recorded figures return to the pre-move values, matching the reverted instruction files.

## Validation plan
- `uv run python tools/check_skill_size.py` after the re-recording: exit 0, no stale row, no regression finding
  (T-004, AC-4).
- `uv run python tools/run_validation_gates.py` selects the size gate for the changed file and passes (T-004).

## Completion criteria
- Both rows hold the post-move figures, the stage note records the before-and-after for both moves, and the gate is
  green (AC-4).

## Out of Scope
- The instruction text moves themselves (rows 4, 6, 7), `rules/toolchain.md` (row 8), the tool (row 1), the
  inventory row (row 3), and the verb allow-list (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 6: re-record the two rows and add the stage note | Completed | — | — | REQ-004 verified at HEAD b3966d3ed: the two recorded rows were at :11 (41,471 B) and :30 (27,812 B) before the edit, matching the Assumptions. Measured at the moment of recording, so the recorded numbers match the gate's own measurement: 41,462 B and 27,804 B. Anchor drift after the edit: the rows are now at :14 and :33 because the stage note added lines above them. Deviation from Method, which asks for one stage-note comment line: the note is four comment lines in the header's own style for the first row, and two comment lines appended to the existing per-row note paragraph for the second row, which the file's format requires because each row keeps its own paragraph. The row for skills/python-test-and-fix/workflow-edge.md was not added: it is 1,371 B, below the default ceiling, as the Assumptions state. Tab-separated row format kept. |
| 2 | Add or update tests per Validation plan | N/A | — | — | covered by the size gate no test change expected, as Compatibility states; the companion test row's nodes cover the baseline parse and the regression rule and stay green (tests/tools/test_check_skill_size.py, 27 nodes passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | T-004 check_skill_size.py exit 0 after the re-recording with no stale row and no regression finding for the two rows (T-004, AC-4). It reports SHRUNK (4) for four other files, which are pre-existing tighten suggestions not owned by this cycle, not failures. run_validation_gates.py exit 0, check_tool_descriptions_sync and check_skill_size passing on the changed file. |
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
- **Requirement ID**: `REQ-004` (the size gate stays green across the moved text)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `tools/check_skill_size_baseline.txt`
