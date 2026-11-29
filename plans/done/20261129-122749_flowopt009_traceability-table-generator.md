## Goal
- Add `tools/generate_requirement_traceability.py`, a read-only generator that prints the mechanical columns of a Plan's `Requirement Traceability` table (requirement, target file, step, acceptance criterion, test), leaving `Status` and the source-evidence wording to the author, and reference it in `issue-to-plan` Step 7.

## Priority
Low

## Scope
- **In-Scope**: the new tool and its tests, the two tool rows in `tools/TOOL_DESCRIPTIONS.md`, and one sentence in `skills/issue-to-plan/workflow.md` Step 7.
- **Out-of-Scope**: judging a Requirement's evidence status; filling `Status` or the source column; changing `tools/amend_plan.py` or `tools/check_workitem_traceability.py`.
- **Dependencies**: N/A: none. The size-fallout Issue it names (flowopt001) is archived.

## Background
- Verified (Step 2): `templates/requirement-traceability.md` defines seven columns; `tools/amend_plan.py` writes one row on amendment (`:326-338`) and `tools/check_workitem_traceability.py` validates the table; no tool generates it.
- Measured over the 8228 target rows of all Plans (Step 2): the `Related Requirement / Acceptance Criterion` cell holds `REQ-n` ids, joined by `,`, `;`, or `/`, usually followed by `AC-n` ids (5433 cells carry an AC id, 2795 do not); 55 cells use a range (`REQ-001..REQ-007` 33, `REQ-001 to REQ-005` 13, `REQ-001–REQ-003` 9); 188 hold no `REQ` id (`—`, `N/A`).
- Comparison with hand-written tables over the last 80 archived Plans (Step 2): 1242 hand-written (requirement, file) pairs; 1112 (90%) are derivable from the target rows; the other 130 are rows for reference files (61) or requirements the target row's cell does not name (69). The generator yields 1965 pairs, a superset, because a cell naming several requirements produces one row per requirement and file. So the Issue's acceptance "equal rows" cannot hold literally; this Plan replaces it by "every derivable hand-written pair is present, differences listed".
- The step column is the phase numbers citing the file (the rule of `tools/append_plan_work_items.py:parse_phase_citations`); hand-written step cells matched exactly in 53% of the derivable pairs because authors list fewer or differently written steps, so the step column is printed for the author to prune.
- `skills/issue-to-plan/workflow.md` is 42351 B with 182 B of headroom (`tools/check_skill_size.py --headroom`, Step 3); the Step 7 sentence is 114 B.

## Problem
The mechanical part of a table of 10 to 16 rows is typed by hand in every Plan.

## Reason for Change
Output tokens and typing errors on every Plan; no correctness risk.

## Implementation Intent
A read-only generator in the style of `tools/fill_affected_areas.py`: print rows, insert only with an explicit flag, report what it cannot map.

## Requirements
- `REQ-001`: the tool reads the `Implementation Target Files` rows (path, requirement cell, `Related Tests` cell), the `Implementation steps` phase citations (a backticked path inside a numbered phase), and the `## Acceptance Criteria` section.
- `REQ-002`: it expands the requirement cell: every `REQ-n` id, and the ranges `REQ-a..REQ-b`, `REQ-a to REQ-b`, and `REQ-a–REQ-b` inclusive with the same zero padding; AC ids and `AC-a to AC-b` likewise.
- `REQ-003`: it prints one row per requirement and target file in the seven-column template format: the requirement, an empty source column, the backticked file, the citing phase numbers, the AC ids of the cell (when the cell has none, the criteria of `## Acceptance Criteria` whose text names the requirement), the test paths of the `Related Tests` cell (or `N/A`), and an empty `Status`.
- `REQ-004`: a cell with no `REQ` id, and a requirement with no cited step, is printed as an `unmapped:` line naming the row and the reason; nothing is guessed. Exit codes: 0 printed (unmapped lines included), 1 a missing section, 2 usage.
- `REQ-005`: `--insert` writes only into `### Requirement Traceability`, replacing a table that holds only the template placeholder row, and refuses a table that already has another row; `--dry-run` prints the diff; the default run writes nothing.
- `REQ-006`: tests cover a synthetic Plan, each range form, the AC fallback, the unmapped cases, the insert and its refusal, the dry run, and the read-only default; a comparison on two archived Plans is recorded.
- `REQ-007`: `tools/TOOL_DESCRIPTIONS.md` has the inventory and description rows, and `issue-to-plan` Step 7 names the tool within the skill's size ceiling.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_requirement_traceability.py` | Create: the new tool (new file) | No tool generates the table | `REQ-001` to `REQ-005`; AC-1 to AC-5 | `tools/fill_affected_areas.py` (sibling generator), `tools/append_plan_work_items.py` (`parse_phase_citations`, `parse_target_rows`), `tools/_atomic_write.py`; `tools/` has no such file (checked in Step 3) | `tests/tools/test_generate_requirement_traceability.py` | Verified |
| `tests/tools/test_generate_requirement_traceability.py` | Create: unit tests (new file) | The new tool needs its tests | `REQ-006`; AC-6 | one test module per tool under `tests/tools/` (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the inventory row and the description row | A new `tools/*.py` needs both rows (`check_tool_descriptions_sync.py`) | `REQ-007`; AC-7 | `fill_affected_areas.py` rows in the inventory and in the `## Work Items` description table (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |
| `skills/issue-to-plan/workflow.md` | Modify: one sentence in Step 7 naming the tool | The workflow lists no tool for the table | `REQ-007`; AC-7 | Step 7 at `:488-501`; 42351 B, ceiling 42533 B, headroom 182 B (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `templates/requirement-traceability.md` | The seven-column format and the placeholder row | `REQ-003`, `REQ-005` |
| `tools/amend_plan.py` | The only writer into the table (`:326-338`) | `REQ-005` |
| `tools/check_workitem_traceability.py` | The validator of the result | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the target rows, phase citations, and acceptance criteria of a synthetic Plan are read as written.
- AC-2 (`REQ-002`): `REQ-001..REQ-003`, `REQ-001 to REQ-003`, `REQ-001–REQ-003`, and `AC-1 to AC-3` each expand to the full list.
- AC-3 (`REQ-003`): over the last 80 archived Plans every derivable hand-written (requirement, file) pair appears in the output (the 130 non-derivable rows are listed by category in the report).
- AC-4 (`REQ-004`): a `—` cell and a requirement with no cited step are reported as `unmapped:`, not guessed.
- AC-5 (`REQ-005`): the default run writes nothing; `--insert` fills a placeholder-only table and refuses a table with a real row; `--dry-run` writes nothing.
- AC-6 (`REQ-006`): the listed tests pass; `ruff`, `mypy`, and `bandit` are clean; the comparison on two archived Plans is recorded.
- AC-7 (`REQ-007`): `tools/check_tool_descriptions_sync.py` and the skill checkers pass; `skills/issue-to-plan/workflow.md` is at most 42533 B.

## Tests
- `REQ-001` to `REQ-006`: `tests/tools/test_generate_requirement_traceability.py` on temporary Plan files.
- The comparison (`routing.md` "Adding a new tool" item 4): the tool on two archived Plans against their hand-written tables, differences by category.

## Documentation Impact
Yes. The two tool rows and the Step 7 sentence (`REQ-007`); `docs/*.md` is not affected.

## Assumptions
- Design decision: the AC column falls back to the criteria that name the requirement because 2795 cells carry no AC id while `## Acceptance Criteria` lines name their requirement (`AC-n (`REQ-nnn`)` in current Plans); a Plan whose criteria do not name requirements gets `—` and an `unmapped:` line.
- Design decision: exit 0 with `unmapped:` lines (not 1), since the printed rows are still useful and the lines are on standard error.
- The Step 7 sentence is 114 B, within the 182 B headroom, so no edge file is needed.
- Overlap (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan adds two rows, a compatible overlap.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether older Plans use another requirement-cell form than the three range forms measured | Only the forms found in 8228 rows are known | A cell the parser cannot read is reported as `unmapped:`, so a new form surfaces in the comparison | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_requirement_traceability.py` | Create | Low: a new tool with no importer | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_generate_requirement_traceability.py` | Create | Low: its own suite | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | 90 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Medium: the instructions every Issue cycle follows | 12 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (4 target rows, one a new module). Architecture: the tool imports the standard library and `tools/_atomic_write.py` after the guarded bootstrap; it copies the small `parse_target_rows` and `parse_phase_citations` logic of `tools/append_plan_work_items.py` (corrected for backticks) rather than importing it, because that module's `IMPL_DIR` constant and `main` make it a script, not a library. Dependency graph: no importer. Historical: a new file. Operational: none.
- Structure: `parse_plan(text)` returns rows, phase citations, and criteria; `expand_ids(cell)` returns the ordered REQ and AC ids with ranges expanded; `build_rows(plan)` returns the rows and the unmapped list; `render(rows)` returns the table text; `insert(plan_text, table)` replaces a placeholder-only table or raises; `main` wires `--insert` and `add_dry_run_argument`.
- Consumer scan (Step 3): a new file with no importer: not affected. Predictable fallout check (Step 3): module size: new file, expected below 12 KB against the 24576 B gate; skill size: `workflow.md` headroom 182 B for a 114 B sentence; pinned counts: `rg` finds no test pinning the number of tools; tool inventory: two rows added; generated blocks not affected.
- Validation baseline (Step 5): new file; `radon cc` is run in the implementation phase; diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Tool and tests (`REQ-001` to `REQ-006`)**
   - [ ] Create `tools/generate_requirement_traceability.py` (`REQ-001` to `REQ-005`).
   - [ ] Create `tests/tools/test_generate_requirement_traceability.py` (`REQ-006`).
2. **Phase 2: Tool rows (`REQ-007`)**
   - [ ] Add the inventory row and the description row to `tools/TOOL_DESCRIPTIONS.md` (`REQ-007`).
3. **Phase 3: Workflow reference (`REQ-007`)**
   - [ ] Add the Step 7 sentence to `skills/issue-to-plan/workflow.md` (`REQ-007`).
4. **Phase 4: Validation (`REQ-006`, `REQ-007`)**
   - [ ] Run the `tools/` validation sequence of `routing.md` "Adding a new tool", the comparison on two archived Plans, the skill checkers, and `tools/check_tool_descriptions_sync.py`; no deploy step, since no `scripts/` or `config/` file changes (`REQ-006`, `REQ-007`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/generate_requirement_traceability.py` | Unit | `uv run pytest tests/tools/test_generate_requirement_traceability.py`; `ruff`, `mypy`, `bandit` on both files | all pass |
| `tools/generate_requirement_traceability.py` | Comparison | the tool on two archived Plans versus their tables; the 80-Plan pair count | every derivable pair present; differences by category |
| `skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md` | Checkers | `tools/check_skill_size.py`, `check_skills_references.py`, `check_skills_heading_cycles.py`, `check_tool_descriptions_sync.py`, `check_module_size.py` | exit 0 |

## Risks
- **Risk**: the printed step column misleads an author who trusts it → **Mitigation**: the tool row says the step column lists every citing phase for the author to prune; Status and source stay empty.
- **Risk**: `--insert` overwrites hand-written rows → **Mitigation**: it refuses any table that holds a row other than the placeholder.
- **Risk**: the Step 7 sentence exceeds the headroom → **Mitigation**: it is 114 B against 182 B, measured with `check_skill_size.py` in Phase 3.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tool and tests | Completed | — | 20261129-130248 |  |
| 2 | Tool rows | Completed | — | 20261129-130248 |  |
| 3 | Workflow reference | Completed | — | 20261129-130248 |  |
| 4 | Validation | Completed | — | 20261129-130600 | tool tests, ruff, mypy, bandit, size gate, sync checker, skill checkers pass; 80-Plan comparison recorded; full suite 16528 passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-125046_01_tools_generate_requirement_traceability.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-125046_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261129-125046_04_skills_issue-to-plan_workflow.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120107_flowopt009_traceability-table-generator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-122749
- **Evidence revision**: afb0a5a7f28b6cd6883028ba333e97a5d155aa26
- **Related target files**: `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/issue-to-plan/workflow.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 | `tools/generate_requirement_traceability.py` | 1 | AC-1 | unit tests | Explicit in issue |
| REQ-002 | Required Changes 2 (ranges); Unresolved Questions | `tools/generate_requirement_traceability.py` | 1 | AC-2 | unit tests | Confirmed by repository evidence |
| REQ-003 | Required Changes 1; Acceptance Criteria 1 (reinterpreted, see Background) | `tools/generate_requirement_traceability.py` | 1 | AC-3 | 80-Plan comparison | Confirmed by repository evidence |
| REQ-004 | Required Changes 2 (print what could not be mapped); Acceptance Criteria 2 | `tools/generate_requirement_traceability.py` | 1 | AC-4 | unit tests | Explicit in issue |
| REQ-005 | Required Changes 3; Acceptance Criteria 3 | `tools/generate_requirement_traceability.py` | 1 | AC-5 | unit tests | Explicit in issue |
| REQ-006 | Testing Expectations | `tests/tools/test_generate_requirement_traceability.py` | 1 | AC-6 | pytest | Explicit in issue |
| REQ-007 | Required Changes 4; Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-7 | `check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-007 | Required Changes 4 | `skills/issue-to-plan/workflow.md` | 3 | AC-7 | skill checkers | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-125046 -->