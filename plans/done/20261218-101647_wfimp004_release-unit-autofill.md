## Goal
- Make `tools/generate_procedures_from_spec.py` set the `**Release unit**` line of each generated procedure from the Plan's `### Release units` and refuse a spec block whose value contradicts the Plan, so a Plan with release units no longer fails the final acceptance step for a field that the Plan already determines.

## Priority
Medium

## Scope
- **In-Scope**: in `render_document`'s caller path, derive each block's expected release unit from the Plan with the same row-to-phase mapping that `tools/append_plan_work_items.py` uses; fill the `**Release unit**` line when the block holds an `N/A` value; report a conflict at generation time when the block names a unit the Plan does not allow; unit tests for a Plan with a unit and a Plan without; the module docstring and the two generator rows of `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: changing the release unit rules or `tools/append_plan_work_items.py`; changing the Plan template or the procedure template; changing the Step 3c text of the skill workflow (it states the hand rule and stays true); the shared defaults and shared block of the spec grammar; a new row-to-phase mapping tool.
- **Dependencies**: The companion-path Plan that the Issue says must land first (wfimp001) is already archived, so nothing is open. The siblings wfimp008 (spec shared defaults) and wfimp002 and wfimp003 touch the same generator, its test module, or `tools/TOOL_DESCRIPTIONS.md`; none is a prerequisite and no ordering bullet is recorded. The row-to-phase mapping is shared with the step-mapping proposal Issue (wfimp005), which has no tool yet; this Plan reuses the mapping that already exists in `tools/append_plan_work_items.py`.

## Background
- The generator rewrites four Traceability bullets and the related-target value, and nothing about release units. In the flowrev batch (2026-12-17) the documents of phases that belong to a release unit of the flowrev008 Plan were generated with `N/A`, `append_plan_work_items.py` reported the mismatch only at the last step, and the field was fixed by hand in three documents. `tools/finalize_procedures.py` now also runs `append_plan_work_items.py --dry-run` once per generation prefix (line 250), which moves the report earlier but not to generation time, and the field is still entered by hand.

## Problem
- A mandatory field that the Plan already determines is left to hand entry and checked late.

## Reason for Change
- Removes a manual fix per document of a release-unit Plan and a late failure after all documents of the Plan were written.

## Implementation Intent
- Read the Plan's `### Release units` with `release_units` and the phases that cite each target row with `parse_phase_citations` of `tools/append_plan_work_items.py`, the same functions whose result that tool checks, so the generator and the acceptance check agree by construction. Per block, the allowed units are those whose phases intersect the phases citing the block's target. With no allowed unit the line stays as it is; with exactly one the `N/A` value is replaced by its name; with several the block must name one of them. A block that names a unit outside the allowed set is a generation error that names the block, the unit, and the phases. When the Plan declares no release unit the code does nothing, so the output is unchanged.

## Requirements
- `REQ-001`: For a Plan that declares release units, a block whose target row is cited in the phases of exactly one unit and whose `**Release unit**` value is `N/A` is written with that unit's name.
- `REQ-002`: A block that names a unit the Plan does not declare, or a unit whose phases do not include a phase citing the block's target, or any unit although no phase of a declared unit cites the row, makes the run fail with `GenerationError` before any write, naming the block and the unit; a row cited in the phases of several units with an `N/A` value is refused with the candidates listed, and accepted when the block names one of them.
- `REQ-003`: For a Plan that declares no release unit, and for a block whose row is outside every unit and whose value is `N/A`, the generated document is byte-identical to the output before the change.
- `REQ-004`: Unit tests cover a Plan with a unit (fill, matching name kept, conflicting name refused, ambiguous row refused and resolved by naming, row outside the unit unchanged) and a Plan without; a generated document passes the release-unit rule of `tools/append_plan_work_items.py`.
- `REQ-005`: The generator's module docstring and its two rows in `tools/TOOL_DESCRIPTIONS.md` state that the `Release unit` line is set from the Plan.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Modify: add the Plan-derived release unit resolution and its use for each block; import the two readers from `tools/append_plan_work_items.py`; update the module docstring | `render_document` (line 107) rewrites four bullets and leaves the body verbatim, so the `**Release unit**` line of a block keeps whatever the spec holds; `_generate` (line 154) has the Plan text but never reads its units | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; AC-1, AC-2, AC-3, AC-6 | `render_document` at line 107 and `_generate` at line 154 (the Plan text is read at line 155); the rule it must agree with at `tools/append_plan_work_items.py:168-190` (`_phase_findings`) and the readers `parse_phase_citations` (line 75) and `parse_release_units` (line 97), over `release_units` and `release_unit` in `tools/_workitem_fields.py:77-120`; `parse_phase_citations` raises `SystemExit` when the Plan has no `## Implementation steps` section (line 164) (checked in Step 3) | `tests/tools/test_generate_procedures_from_spec.py` | Verified |
| `tests/tools/test_generate_procedures_from_spec.py` | Modify: add tests for a Plan with a unit and a Plan without | The module has no release unit test: `_plan_text` (line 44) has no `Implementation steps` or `### Release units` and `_BODY` (line 29) has no `**Release unit**` line | `REQ-004`; AC-4, AC-5 | `_plan_text` at line 44, `_BODY` at line 29, fixture `root` at line 67 that stubs `run_checker`, `_run` at line 75 (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the release unit to the generator's two rows | Row at line 205 and row at line 404 say the tool rewrites the four Traceability bullets (plus the companion list) and that these are the only fields it sets | `REQ-005`; AC-6 | The rows at lines 205 and 404 (checked in Step 3); `tools/check_tool_descriptions_sync.py` guards `tools/`↔`TOOL_DESCRIPTIONS.md` drift (`AGENTS.md` Global Rule 9) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/append_plan_work_items.py` | Owns the rule the generated value must satisfy (`_phase_findings`, lines 168-190) and the two readers the generator reuses; it is not modified | `REQ-001`, `REQ-002`, `REQ-004` |
| `tools/_workitem_fields.py` | `release_units` (line 100) parses `**Unit**: {name} \| **Phases**: {N, N}`; `release_unit` (line 77) reads the document line and returns `None` for `N/A` | `REQ-001`, `REQ-002` |
| `templates/implementation-procedure.md` | The `## Scope` line `**Release unit**: N/A: not part of a release unit` (line 25) and the Release unit note (line 101) | `REQ-001`, `REQ-003` |
| `skills/plan-to-implementation-procedure/workflow.md` | Step 3c lines 326-329 state the hand rule that the tool now applies for spec-driven generation; the text stays true and the file has 17 B of size headroom, so it is not modified | `REQ-005` |
| `tools/_workitem_release_unit_check.py` | The strict grammar check of the Plan's `### Release units` block; the generator relies on `finalize_plan.py` having validated it | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): For a Plan with a unit whose phases cite a block's target, the generated document has `**Release unit**: {unit name}` and no hand edit.
- AC-2 (`REQ-002`): A block that names an undeclared unit, a unit whose phases do not cite its row, or a unit although the row is outside every unit fails with an error naming the block and the unit, and nothing is written; an ambiguous row with `N/A` fails listing the candidate units and is accepted when the block names one of them.
- AC-3 (`REQ-003`): For a Plan without units, and for a row outside every unit, the document equals the output before the change; the existing tests pass without edits to their assertions.
- AC-4 (`REQ-004`): For every generated document of the unit fixtures, `collect_findings` of `tools/append_plan_work_items.py` returns no release unit finding.
- AC-5 (`REQ-004`): The new tests fail when the resolution is removed from the generator.
- AC-6 (`REQ-005`): The module docstring and both rows describe the Plan-derived `Release unit` line, and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: a Plan whose `### Release units` names phases 1 and 2 and whose steps cite the block's target in phase 1: a block with `N/A` gets the unit name; a block that already names that unit is unchanged.
- `REQ-002`: a block naming an undeclared unit, a unit whose phases do not cite its row, and a unit for a row outside every unit each raise `GenerationError`, and `_run` returns 2 and writes no document.
- `REQ-002`: a row cited by phases of two units: `N/A` is refused with both names listed; naming one is accepted.
- `REQ-003`: a Plan without `### Release units`, with and without a `**Release unit**` line in the body, produces output equal to the body with only the four bullets rewritten; a row outside every unit keeps its `N/A` line.
- `REQ-004`: build `DocInfo` values from generated documents and assert `tools.append_plan_work_items.collect_findings` reports no finding for them.

## Documentation Impact
- `N/A: no docs/*.md describes this tool`; `rg` over `docs/` found no mention of `generate_procedures_from_spec`. The only documentation change is the two `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-005`), as the Issue's Documentation Impact states.

## Assumptions
- A value that is `N/A` in any wording (`tools/_workitem_fields.py` `is_na`) means the spec did not name a unit and is filled from the Plan; only a value that names a unit can conflict. This avoids rejecting the template default and matches how the acceptance check reads the field (`release_unit` returns `None` for `N/A`).
- A Plan without a `### Release units` declaration leaves the generator untouched, including for a block that names a unit: the acceptance check still reports that late. This keeps the Issue's constraint that such a Plan produces unchanged output.
- A row that several steps cite is assigned by the acceptance rule, not by choosing one phase: the allowed units are those with any phase in the row's citing phases (`set(cited) & set(units[unit])`, `tools/append_plan_work_items.py:178`); one allowed unit is filled, several need a decision by the spec author. This resolves the Issue's open question without inventing a priority between phases.
- A block that has no `**Release unit**` line is a generation error only when a unit must be written; otherwise it is left as is, because the spec grammar does not require the line.
- Overlap judgment (Step 8b): the finalize-hook-parity Plan (wfimp002) and the stale-marker Plan (wfimp003) also target `tools/TOOL_DESCRIPTIONS.md`; they edit the finalize and detector rows, this Plan edits the generator's two rows, so no row is shared and the designs do not contradict each other.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the sibling Issue `issues/20261217-195119_wfimp008_spec-shared-defaults.md` will restructure `render_document` or the spec grammar in a way that moves this Plan's insertion point | That Issue has no Plan yet | Coordinate when either Plan is implemented; the later one rebases on the earlier | False |
| UNK-02 | Whether the step-mapping tool of `issues/20261217-195116_wfimp005_step-mapping-proposal.md` will replace `parse_phase_citations` as the shared row-to-phase mapping | That tool does not exist | Keep the call in one helper so a later switch changes one line; no action in this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Modify | Low: callers are its own `_generate` and its test module; the CLI and exit codes are unchanged | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_generate_procedures_from_spec.py` | Modify | Low: one test module | N/A | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | N/A | N/A | not applicable (not rsynced) |

## Design
- Path A: 3 target rows, no public or runtime interface change, no schema change. The CLI, its arguments, and its exit codes are unchanged; a spec that contradicts the Plan now fails earlier with exit 2, as every other validation error of the tool does.
- Chosen approach: a helper that returns, for a Plan text, the unit declarations and the phase citations, and a function that returns the line value for a block (`None` when nothing changes). `_generate` calls it once per block before `render_document`, and `render_document` replaces the single `**Release unit**` line when a value is returned. The units are read first, and the phase citations only when at least one unit exists, so a Plan without units never reaches `parse_phase_citations`, whose `SystemExit` on a Plan without an `## Implementation steps` section would otherwise bypass `main`'s error handling; a `SystemExit` from it with units present is converted to `GenerationError`. `_generate` is already at complexity B (9), so the logic lives in the helpers and `_generate` gains only the call.
- Alternatives not chosen: (a) a new copy of the phase-citation parser in the generator: it can drift from the acceptance rule, which is the defect class of this Issue; (b) leaving filling to the author and only failing on a conflict: the Issue's acceptance criteria require the unit name without hand editing; (c) picking the lowest phase when several units match: the acceptance rule accepts any allowed unit, so a silent pick could differ from the author's intent.
- Predictable fallout check (checked in Step 3): module size 8471 B for the generator against the 32768 B gate, so no split row; no covered instruction file gains text, so no skill-size row; no tool is added or removed, so the inventory gains no row and the two existing rows are target row 3; no test pins a count affected by this change. Consumer scan: not applicable, no symbol is renamed or removed; `render_document` gains an optional parameter, and the only caller outside the module is the test helper `_render` (`tests/tools/test_generate_procedures_from_spec.py`).
- Validation baseline (checked in Step 5): `radon cc` on the generator reports `_generate` B (9), `parse_spec` B (8), `validate_blocks` B (7), `_run_checks` A (5), `render_document` A (4); `vulture --min-confidence 80` reports nothing (exit 0); `bandit` reports 0 issues. diff-cover reads `scripts/` only and no `scripts/` file changes, so the diff-cover baseline is `N/A: no scripts/ change`; the 90% threshold of `rules/toolchain.md` section 7 is not measurable for this Plan.

## Implementation steps
1. **Phase 1: Generator change**
   - [ ] In `tools/generate_procedures_from_spec.py`, import `parse_phase_citations` and `parse_release_units` from `tools/append_plan_work_items.py`, add the resolution helpers, call them for each block, and update the module docstring (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; `tools/generate_procedures_from_spec.py`)
2. **Phase 2: Tests**
   - [ ] In `tests/tools/test_generate_procedures_from_spec.py`, add the Plan-with-unit and Plan-without tests and the acceptance-rule test; confirm the fill and conflict tests fail against the current generator (`REQ-003`, `REQ-004`; `tests/tools/test_generate_procedures_from_spec.py`)
3. **Phase 3: Documentation**
   - [ ] Update the generator's rows at lines 205 and 404 of `tools/TOOL_DESCRIPTIONS.md` (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan commands. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-001`, `REQ-004`; `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_generate_procedures_from_spec.py` | Unit | `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v` | New and existing tests pass; the fill and conflict tests fail when the resolution is removed |
| `tools/generate_procedures_from_spec.py` | Static | `uv run ruff format tools/generate_procedures_from_spec.py tests/tools/test_generate_procedures_from_spec.py`, `uv run ruff check` on both, `uv run mypy tools/generate_procedures_from_spec.py`, `uv run bandit tools/generate_procedures_from_spec.py`, `uv run radon cc tools/generate_procedures_from_spec.py -s` | No findings; `_generate` is not more complex than B (9) |
| `tools/generate_procedures_from_spec.py` | Smoke on live data | Call the resolution helper with the text of `plans/done/20261215-193200_sessrev007_reset-all-session-counters.md` (three units) and the target of each of its rows, and compare the result with the `**Release unit**` line of the archived procedure of the same row under `implementations/done/20261216-073733_*` | The helper returns the unit that each archived procedure names (for example `declaration + reset + summary reads + their test updates` for `scripts/agent/context.py`) and `None` for a row whose archived procedure names `N/A` |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file), `git diff --stat -- skills/` | Exit 0; no diff under `skills/` |

## Risks
- **Risk**: The generator now depends on two public readers of `tools/append_plan_work_items.py`, so a rename or a change of their return shape breaks it → **Mitigation**: the new tests import and exercise them, and the acceptance-rule test compares both tools on the same fixtures, so a drift fails the test module at once; likelihood is low.
- **Risk**: A spec that previously generated now fails because it names a unit that the Plan contradicts → **Mitigation**: that spec would fail `append_plan_work_items.py` later anyway; the error names the block, the unit, and the phases, and nothing is written (the pass-timestamp marker stays unwritten as for the other validation errors).
- **Risk**: `parse_phase_citations` reads only backticked paths of the Plan's `## Implementation steps`, so a Plan that cites a row in prose resolves no phase and the row looks outside every unit → **Mitigation**: the acceptance check reads the same citations, so both tools agree; `finalize_plan.py` already flags a plain path citation (`plain-path-citation`).
- **Risk**: Sibling Issues wfimp008, wfimp002, and wfimp003 edit the same generator, test module, or `tools/TOOL_DESCRIPTIONS.md` and can conflict textually → **Mitigation**: this Plan touches only the release unit resolution and its docstring and rows; the later Plan rebases on the earlier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Generator change in `tools/generate_procedures_from_spec.py` | Completed | — | 20261218-113747 |  |
| 2 | Tests in `tests/tools/test_generate_procedures_from_spec.py` | Completed | — | 20261218-113747 |  |
| 3 | Documentation in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-113747 |  |
| 4 | Verification of all three files | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-103008_01_tools_generate_procedures_from_spec.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261218-103008_03_tools_TOOL_DESCRIPTIONS.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195115_wfimp004_release-unit-autofill.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-101647
- **Evidence revision**: 069c409e84923abe0f5ed213e27fd163d2ffe21a
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes, Acceptance Criteria; `tools/generate_procedures_from_spec.py:107-130`, `tools/append_plan_work_items.py:168-190` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-6 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes, Acceptance Criteria, Unresolved Questions; `tools/append_plan_work_items.py:175-190` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-6 | `tests/tools/test_generate_procedures_from_spec.py` | Derived from confirmed evidence |
| REQ-003 | Issue: Constraints | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-6 | `tests/tools/test_generate_procedures_from_spec.py` | Explicit in issue |
| REQ-005 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md` lines 205 and 404 | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-6 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes, Testing Expectations | `tests/tools/test_generate_procedures_from_spec.py` | 2, 4 | AC-4, AC-5 | `tests/tools/test_generate_procedures_from_spec.py` | Explicit in issue |
| REQ-005 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md` lines 205 and 404 | `tools/TOOL_DESCRIPTIONS.md` | 3, 4 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-103008 -->
