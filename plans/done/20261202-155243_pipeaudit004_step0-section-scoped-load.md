## Goal
- Stop `issue-creator` from loading two whole shared files at Step 0 for a few sections: add a small read-only tool that prints named sections of a Markdown file, and change the issue-creator required reading to load only the seven sections it cites, so each invocation reads about 24 KB less with every rule still reachable.

## Priority
Low

## Scope
- **In-Scope**: a new tool that prints named sections of one Markdown file with tests and a tool-description row; the Required reading block of `skills/issue-creator/SKILL.md` for `skills/DESIGN.md` and `rules/ai-execution.md`; a recorded before/after measurement of the stage's required reading.
- **Out-of-Scope**: other stages and other shared files (`rules/workflow-lifecycle.md`, `rules/skill-runtime.md`, the three workflow files), splitting any shared file, moving sections of the workflow files (covered by the earlier Step 0 work), rewording any rule, and the citation fixes of the skill-citation Plan (pipeaudit001) and the entry-prompt Plan (pipeaudit005).
- **Dependencies**: N/A: none. The Plans for the skill-citation issue (pipeaudit001), the batch-generator issue (pipeaudit002), and the tool-reference issue (pipeaudit003) also edit `tools/TOOL_DESCRIPTIONS.md`, in other rows; the overlap is compatible.

## Background
Verified against master on 2026-12-02 (checked in Step 2 and Step 3):
- The `issue-creator` Required reading lists `skills/DESIGN.md` (named sections: Evidence labels, Confidence levels, No secrets in output, Avoid implementation-reference duplication, Docs content policy — remove) and `rules/ai-execution.md` (Sequential Target Processing (Base), Repository Tool Usage). The `issue-creator` workflow cites exactly these sections of the two files and no others.
- Measured: the seven sections total 7651 B (DESIGN.md 3438 B in five sections, ai-execution 4213 B in two) of 31607 B for the two files, so 23956 B (76 percent) of what the stage reads from them is unused. Its whole required reading is about 91.5 KB including the always-loaded 18.3 KB.
- None of the seven sections contains a heading-like line inside a fenced code block, so a heading-bounded extraction is exact.
- `tools/view_workitem.py show` prints named sections but rejects any path that is not a work item (`ERROR: not a work item path`); no other tool prints named sections of an instruction file. `tools/_workitem_markdown.py` provides `find_heading` and `section_bounds` (exact heading line, section ends at the next heading of the same or a higher level) and imports nothing from `tools`.
- The earlier Step 0 reduction (`issues/done/20261127-120111_flowopt013_step0-load-reduction.md`) moved sections of the three workflow files and did not examine whole-file loads of shared files.
- The owner chose, in this cycle, to read sections only and limit the change to `issue-creator`, with no splitting of the shared files.
- A new tool name must follow the `<verb>_<target>.py` convention checked by `tools/check_tool_descriptions_sync.py`; `view` is an allowed verb.

## Problem
Tokens are spent on every `issue-creator` invocation for sections it does not use. The saving cannot come from rewording; it needs a reliable way to read part of a file in one call, and the way must fail loudly when a heading is renamed, not silently return nothing.

## Reason for Change
Input tokens on every issue-creation cycle, with no correctness change. Low priority: cost only.

## Implementation Intent
- Add one small read-only tool over the existing leaf parser that prints the requested sections verbatim and fails closed when a heading is absent.
- Change only the two list items of the Required reading block; keep the other items and the fallback of reading the whole file.
- Record the measurement and the chosen approach in the change description; touch no other stage.

## Requirements
- `REQ-001`: A new tool `tools/view_md_sections.py` prints, for one Markdown file under the repository, each requested section (the heading line and the body up to the next heading of the same or a higher level) verbatim and in request order; heading-like lines inside fenced code blocks do not end a section; when any requested heading is absent it prints nothing to standard output, names the missing heading on standard error, and exits 1; a usage error, a missing file, a non-Markdown path, or a path outside the repository exits 2.
- `REQ-002`: Tests cover verbatim output, request order, a fenced heading-like line, a missing heading (empty standard output, exit 1), a non-Markdown path and a path outside the repository (exit 2), and a regression test that the seven `issue-creator` headings exist and extract non-empty in the real `skills/DESIGN.md` and `rules/ai-execution.md`, so a heading rename fails a test.
- `REQ-003`: `tools/TOOL_DESCRIPTIONS.md` has the inventory row and the reference row of the new tool, and `tools/check_tool_descriptions_sync.py` passes.
- `REQ-004`: The Required reading block of `skills/issue-creator/SKILL.md` loads `skills/DESIGN.md` and `rules/ai-execution.md` through one tool call each for the cited sections, states that exit 1 means read the whole file, and leaves the other items unchanged; the before and after bytes of the stage's required reading are recorded in the change description.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`; every row is `Verified`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/view_md_sections.py` | Create: thin CLI over `section_bounds` that prints named sections and fails closed | No tool prints named sections of an instruction file in one call | REQ-001 / AC-1, AC-2, AC-3 | `tools/view_workitem.py show` rejects non-work-item paths; `tools/_workitem_markdown.py` has the parser; new file, `tools/` exists (checked in Step 3) | `tests/tools/test_view_md_sections.py` | Verified |
| `tests/tools/test_view_md_sections.py` | Create: tests for the tool and the drift guard over the real files | New tool needs tests; a heading rename must fail a test | REQ-002 / AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_find_tool.py` shows the pattern for a small tool's tests; seven headings verified in the real files (checked in Step 3) | N/A: companion test of the tool row; exercised by that row's validation | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the inventory row and the reference row of the new tool | `check_tool_descriptions_sync.py` requires every public tool to be listed | REQ-003 / AC-5 | The sync checker compares the file with `tools/*.py`; rows for similar tools exist (checked in Step 3) | N/A: tool inventory; checked by `tools/check_tool_descriptions_sync.py` | Verified |
| `skills/issue-creator/SKILL.md` | Modify: Required reading loads two shared files by section | Whole-file loads read about 24 KB of unused sections | REQ-004 / AC-6, AC-7 | Required reading block lists the two files with their section names; headroom 11049 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_workitem_markdown.py` | `find_heading` and `section_bounds` are reused by the tool | REQ-001 |
| `tools/find_tool.py` | Pattern of a small read-only CLI with exit codes and a `main(argv)` entry point | REQ-001 |
| `tools/check_tool_descriptions_sync.py` | Naming convention (`view` is an allowed verb) and the inventory check | REQ-003 |
| `skills/DESIGN.md` | Source of five of the cited sections; the drift-guard test reads it | REQ-002 |
| `rules/ai-execution.md` | Source of two of the cited sections; the drift-guard test reads it | REQ-002 |
| `skills/issue-creator/workflow.md` | Confirms which sections the stage cites | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): for a file and a list of present headings the tool prints each section verbatim in request order, with exit 0.
- AC-2 (REQ-001, REQ-002): a heading-like line inside a fenced code block does not end a section.
- AC-3 (REQ-001, REQ-002): when any heading is absent the tool prints nothing to standard output, names it on standard error, and exits 1; a missing file, non-Markdown path, or path outside the repository exits 2.
- AC-4 (REQ-002): a test fails when any of the seven `issue-creator` headings is renamed or removed in the real files.
- AC-5 (REQ-003): `uv run python tools/check_tool_descriptions_sync.py` passes with the new rows.
- AC-6 (REQ-004): the commands written in the Required reading block run as written and print the seven sections (7651 B of the two files, against 31607 B read whole before).
- AC-7 (REQ-004): the change description records the before and after bytes of the stage's required reading and the chosen approach; `uv run python tools/check_skill_size.py` and `uv run python tools/check_skills_references.py` pass.

## Tests
- `REQ-001`, `REQ-002`: `tests/tools/test_view_md_sections.py` (verbatim output, order, fenced line, missing heading, non-Markdown and outside-repository paths, and the drift guard over the real files).
- `REQ-003`: `tools/check_tool_descriptions_sync.py`.
- `REQ-004`: running the two commands of the Required reading block against the real files, and `tools/check_skills_references.py`.

## Documentation Impact
N/A: no `docs/*.md` change. The affected documents are one skill file and the tool description rows, listed as target rows.

## Assumptions
- The change is limited to `issue-creator` and to `skills/DESIGN.md` and `rules/ai-execution.md`, as the owner decided; `rules/skill-runtime.md` (about 2 KB unused for this stage) and the other stages are left for a later decision.
- The tool prints the sections of any Markdown file under the repository, so other stages can adopt it later without a change.
- A heading rename in either shared file is caught by the drift-guard test and by the tool's exit 1, and the Required reading text tells the AI to read the whole file on exit 1.
- Overlap judgment (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also a target of the Plans for the skill-citation issue (pipeaudit001), the batch-generator issue (pipeaudit002), and the tool-reference issue (pipeaudit003). Those Plans edit the rows of other tools; this Plan adds two new rows. The rows are disjoint, so the overlap is compatible and needs no ordering.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the AI follows the two-command Required reading reliably in practice | Observation of the next issue-creator cycles | The fallback (read the whole file on exit 1) bounds the harm; check the next batch of issue-creator runs and record the result | False |
| UNK-02 | Whether other stages should adopt the tool, and `rules/skill-runtime.md` for this stage | A measurement per stage, and the owner's decision (out of scope here) | Leave to a later issue; the tool is generic | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/view_md_sections.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_view_md_sections.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `skills/issue-creator/SKILL.md` | Modify | Medium | 2 | High (91% single author) | not applicable (not rsynced) |

## Design
Path B (creates a new module). Analysis recorded in this cycle:
- Architecture: the tool imports `tools._workitem_markdown` (a leaf module that imports nothing from `tools`) and the standard library only; nothing imports the tool. `.importlinter` has no contract over `tools/`, so there is no layer rule to satisfy.
- Dependency graph: no caller exists; the only consumer is the instruction text of `skills/issue-creator/SKILL.md`. `tools/_workitem_markdown.py` is read-only for this Plan.
- Decision (python-design Step 4 entry): a new tool `tools/view_md_sections.py` with the command line `view_md_sections.py FILE --section "<heading line>" [--section ...]`, where each heading is the full heading line including its `#` marks, matched exactly; output is each section verbatim in request order, separated by one blank line; fence-aware by masking fenced lines before calling `section_bounds` and slicing the original lines; exit 0 success, 1 a heading is missing (nothing on standard output), 2 usage or file error.
  - Alternatives considered: (1) an `awk` one-liner in the skill: rejected, it returns empty output without an error when a heading is renamed and cannot be tested; (2) `Read` with offsets from `rg -n` line numbers: rejected, two calls and line numbers that drift; (3) extend `tools/view_workitem.py show` to other paths: rejected, it is a work-item viewer whose contract rejects other paths; (4) split `skills/DESIGN.md` and `rules/ai-execution.md`: rejected by the owner's decision, and it would change many section citations.
  - Compatibility impact: none for existing callers (a new tool and a changed reading instruction); the shared files and their citations are untouched.
  - Reversibility: easy; reverting the `SKILL.md` edit restores whole-file reads, and the tool is independent.
- Required reading text (target shape): keep the `templates/issue.md`, `rules/skill-runtime.md`, and `rules/filename-collision.md` items as they are; replace the two list items by a short sentence naming the seven sections and the two commands (`uv run python tools/view_md_sections.py skills/DESIGN.md --section "### Evidence labels" ...` and the same for `rules/ai-execution.md` with `"## Sequential Target Processing (Base)"` and `"## Repository Tool Usage"`), with the rule that exit 1 means read the whole file. The growth of `SKILL.md` is about 300 B against 11049 B of headroom.
- Predictable fallout check (recorded per `workflow-edge.md`): module size: the new tool is small, far below the 24576 B gate; skill size: `skills/issue-creator/SKILL.md` 9431 B with 11049 B headroom, no baseline entry to lower (it is under the default limit); pinned counts: no test pins the tool count (`tests/` references `TOOL_DESCRIPTIONS.md` only in the finder and generator tests); tool inventory: one tool added, so the inventory and reference rows and `check_tool_descriptions_sync.py` apply; generated blocks: none.
- Persisted schema check: not applicable.
- Historical analysis (30 days): `tools/TOOL_DESCRIPTIONS.md` 115 commits, `tools/_workitem_markdown.py` 2, `skills/issue-creator/SKILL.md` 2. The high churn of the description file means the two new rows must be added against current content.
- Operational dependency inspection: no MCP server, port, or database is touched.
- Validation quality baseline: N/A: the Python targets are new files, so there is no prior baseline; the neighbouring leaf module `tools/_workitem_markdown.py` has complexity A throughout (radon). Diff coverage: N/A: `[tool.coverage.run] source` is `scripts` and no target row is under `scripts/`.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Create the tool and its tests**
   - [ ] Create `tools/view_md_sections.py` with the contract of REQ-001 (REQ-001)
   - [ ] Create `tests/tools/test_view_md_sections.py` including the drift guard over the real files (REQ-002)
2. **Phase 2: Register the tool**
   - [ ] In `tools/TOOL_DESCRIPTIONS.md`, add the inventory row and the reference row (REQ-003)
3. **Phase 3: Switch the Required reading**
   - [ ] In `skills/issue-creator/SKILL.md`, replace the two whole-file items by the two section commands with the exit 1 fallback (REQ-004)
4. **Phase 4: Verification and measurement** (no deployment: no `scripts/` or `config/` file changes; hand-off to `git-commit-and-sync`)
   - [ ] Run the two commands of the Required reading block on the real files, record the before and after bytes in the change description, then run ruff, mypy, bandit on the new tool, `uv run pytest tests/tools/test_view_md_sections.py`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-004)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/view_md_sections.py` | Unit | `uv run pytest tests/tools/test_view_md_sections.py -v` | All pass, including the drift guard |
| `tools/view_md_sections.py` | Static | `uv run ruff format --check tools/view_md_sections.py`; `uv run ruff check tools/view_md_sections.py`; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/view_md_sections.py -c pyproject.toml` | Clean |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory | `uv run python tools/check_tool_descriptions_sync.py` | Passes (naming and inventory) |
| `skills/issue-creator/SKILL.md` | Real-file run and consistency | the two commands of the Required reading block; `uv run python tools/check_skills_references.py`; `uv run python tools/check_skill_size.py` | Seven sections printed (7651 B of 31607 B); no findings |
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No `Fail` or `Blocked` |

## Risks
- **Risk**: a heading is renamed in a shared file and the AI silently loses a section → **Mitigation**: the tool exits 1 with empty standard output, the Required reading text says to read the whole file then, and the drift-guard test fails on a rename.
- **Risk**: the fence masking mishandles an unusual fence (for example a fence inside a list item) and ends a section early → **Mitigation**: the seven sections were verified to contain no heading-like line in a fence, and a test over the real files asserts non-empty extraction; the fence rule is tested with a fixture.
- **Risk**: the AI skips the commands and reads whole files anyway → **Mitigation**: the saving is lost but nothing else is; observe the next cycles (UNK-01).
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` has the highest churn, so a concurrent edit conflicts → **Mitigation**: add only the two rows and re-read the file immediately before the edit.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the tool and its tests | Completed | — | 20261202-165457 |  |
| 2 | Register the tool | Completed | — | 20261202-165457 |  |
| 3 | Switch the Required reading | Completed | — | 20261202-165457 |  |
| 4 | Verification and measurement | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-161730_01_tools_view_md_sections.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-161730_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161730_04_skills_issue-creator_SKILL.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-155243
- **Evidence revision**: e611c12eb5826cef9b701f29ad33a339dea1fc3b
- **Related target files**: `tools/view_md_sections.py`, `tests/tools/test_view_md_sections.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/issue-creator/SKILL.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Owner decision (read sections only) | `tools/view_md_sections.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_view_md_sections.py` | Derived from confirmed evidence |
| REQ-002 | Issue Testing Expectations and Acceptance Criteria | `tests/tools/test_view_md_sections.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_view_md_sections.py` | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes (tool inventory) and routing Adding a new tool | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-5 | Validation plan: inventory row | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (Step 0 lists) and Background (measurement) | `skills/issue-creator/SKILL.md` | 3 | AC-6, AC-7 | Validation plan: real-file run and consistency row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-161730 -->
