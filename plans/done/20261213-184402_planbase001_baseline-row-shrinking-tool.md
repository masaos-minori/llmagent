## Goal
- Make a shrinking baselined file reach the Plan's frozen scope, by stating in `templates/plan.md`'s `Implementation Target Files` rules that a checker baseline file gets its own row when a change moves a baselined file's size in either direction, and that a shrink tightens the recorded row in the same change.

## Priority
Low

## Scope
- **In-Scope**: one bullet in `templates/plan.md`'s `Implementation Target Files` rules list (the guidance subsection), written as a Plan-writing placement rule.
- **Out-of-Scope**: the values in any baseline file — the advisory `IMPROVED BASELINE ENTRIES` entries measured at HEAD (`check_docs_consistency.py`, `check_docs_quality.py`, `generate_reference_table.py` in `tools/check_module_size_tools_baseline.txt`; four `skills/**/workflow.md` entries in `tools/check_skill_size_baseline.txt`) are left for a separate sweep pass the owner may file; the size checkers' advisory-report behavior and exit codes; `tools/TOOL_DESCRIPTIONS.md`; any second statement of the rule in `routing.md`, `rules/`, or `skills/`.
- **Dependencies**: N/A: none. The sibling repair pass (id `sizebase001`) already landed its own baseline row and this Plan does not wait for it.

## Background
- The Issue was filed from the `sizebase001` cycle. Its source pass, the archived `plans/done/20261211-090423_stale001_stale-refs-mutants-noise.md`, states `REQ-003` as "MUST NOT exceed 40884 bytes ... and `tools/check_module_size_tools_baseline.txt` MUST NOT be edited" and lists that file in its `Reference Files` as "read to measure against it, never edited". The tool then shrank to 40812 B, the gate reported the improvement, and nothing recorded it (`checked in Step 2`).
- `tools/check_module_size.py` and `tools/check_skill_size.py` treat a shrink as advisory: the `improved` entries print after the failure return and the run still exits 0 (`tools/check_module_size.py:217-233`), so an unactioned report leaves permanent slack. At HEAD the two gates still leave slack: `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports `IMPROVED BASELINE ENTRIES (3)` and `uv run python tools/check_skill_size.py` reports four shrunken `skills/**/workflow.md` entries, both exit 0 (`checked in Step 3`).
- The Issue's gap is confirmed at HEAD, in a relocated place. `templates/plan.md` moves its instruction text out of the ```markdown skeleton into `## Guidance for the sections of the skeleton` (commit `de4f9ecf8`), and the per-row rules list now lives in that guidance under `### Implementation Target Files`. Its second rule bullet reads "Record a test, configuration, schema, migration, deployment, or documentation file as its own row when it requires modification" — a baseline `.txt` is not in that list, and the `### Reference Files` guidance says a reference file "MUST NOT be modified", so a baseline file still has no explicit home (`checked in Step 2`).
- Placement headroom, re-measured at HEAD with `uv run python tools/check_skill_size.py --headroom`: `templates/plan.md` 13879 B / ceiling 20480 B / 6601 B headroom; `rules/tool-gates.md` 20469 B / 11 B; `skills/issue-to-plan/workflow.md` 40003 B / ceiling 40003 B (its own baseline) / 0 B. The Issue's numbers (13207 B, 7273 B, 20470 B, 10 B) are stale and are corrected here (`checked in Step 3`).
- `rules/tool-gates.md` line 22 already states the shrink-only tools baseline and line 44 the advisory shrink of the skill gate; those rows are gate statements, not Plan-scope rules, and they carry 11 B of headroom (`checked in Step 3`).

## Problem
Planner guidance does not say what happens to a baseline row when a change shrinks the file it records, so a Plan can keep the baseline in `Reference Files`, leave the recorded ceiling stale, and leave the gate's advisory report unactioned.

## Reason for Change
The baseline is documented as shrink-only, yet nothing in the Plan-writing guidance routes a shrink to the baseline row. The one-row repair (`sizebase001`) is done; the recurring gap is the rule this Plan adds. Both size gates still print unactioned advisory entries at HEAD.

## Implementation Intent
Add one bullet to `templates/plan.md`, as a placement rule rather than a tool change, inside the guidance subsection that now owns the `Implementation Target Files` rules list and outside the ```markdown skeleton, so a generated Plan carries the rule only when a Plan is written and the skeleton stays unchanged.

## Requirements
- `REQ-001`: `templates/plan.md` gains one bullet in its `Implementation Target Files` rules list stating that a checker baseline file gets its own row when a change moves a baselined file's size in either direction, and that a shrink MUST tighten the recorded row in the same change rather than leave the gate's advisory report unactioned.
- `REQ-002`: the rule is stated once. `skills/issue-to-plan/workflow.md`, `rules/tool-gates.md`, `routing.md`, and `templates/plan.md`'s other sections carry no restatement of it.
- `REQ-003`: the addition stays inside `templates/plan.md`'s 20480 B ceiling with positive headroom, lands outside the ```markdown fence so no `## ` heading of the skeleton and no generated Plan changes, and keeps `tools/check_skill_size.py` and `tools/check_workitem_structure.py` clean.
- `REQ-004`: no baseline file, no size checker, and no tool inventory row is edited by this change; `tools/check_module_size_tools_baseline.txt`, `tools/check_skill_size_baseline.txt`, and `tools/TOOL_DESCRIPTIONS.md` stay byte-identical.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `templates/plan.md` | Modify | The per-row rules list has no baseline-file rule; the new bullet gives a size baseline an explicit row instead of letting a Plan keep it as a read-only reference | `REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3 | `templates/plan.md:149-167` holds the rules list in `## Guidance for the sections of the skeleton` (moved out of the skeleton by commit `de4f9ecf8`); `templates/plan.md:171` forbids modifying a `Reference Files` row; `tools/check_skill_size.py --headroom` reports 13879 B and 6601 B headroom (checked in Step 3) | `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_skill_size.py`, `tests/tools/test_check_workitem_structure.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size.py` | Owns the advisory `IMPROVED BASELINE ENTRIES` report and the exit-status rule the bullet describes; read, not edited | `REQ-001`, `REQ-004` |
| `tools/check_skill_size.py` | Shares the baseline-ceiling model and provides the headroom measurement that decides placement | `REQ-001`, `REQ-003` |
| `tools/check_module_size_tools_baseline.txt` | Records the shrink-only tools ceilings, including the `detect_stale_references.py` row the source pass left at 40884 B; must stay unchanged by this Plan | `REQ-004` |
| `tools/check_skill_size_baseline.txt` | Records the skill, rule, prompt, and template ceilings; must stay unchanged by this Plan | `REQ-004` |
| `rules/tool-gates.md` | Gate rows 22 and 44 already state the shrink-only baseline and the advisory shrink; read to keep the new bullet from restating them | `REQ-002` |
| `skills/issue-to-plan/workflow.md` | The alternative home the Issue names; read to confirm it defers to the template for row rules and has 0 B headroom | `REQ-002` |
| `templates/issue.md` | Names the Issue fields this Plan maps, including the two `不明` Unresolved Questions carried to `Unknowns` | `REQ-001` |
| `plans/done/20261213-005713_sizebase001_tighten-size-baseline.md` | The sibling pass that filed this Issue and recorded the placement decision UNK-01 | `REQ-001` |
| `plans/done/20261211-090423_stale001_stale-refs-mutants-noise.md` | The archived Plan whose `REQ-003` and `Reference Files` row are the defect this rule prevents | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `templates/plan.md`'s `### Implementation Target Files` rules list contains one added bullet naming the baseline-row rule, in the guidance section rather than the skeleton.
- AC-2 (`REQ-002`): `git diff` shows one added bullet in `templates/plan.md` and no other file change; `rg -F "MUST tighten the row" templates/ skills/ rules/ prompts/ routing.md` matches only `templates/plan.md`.
- AC-3 (`REQ-003`): `uv run python tools/check_skill_size.py --headroom templates/plan.md` reports positive headroom against the 20480 B ceiling, `uv run python tools/check_skill_size.py` exits 0, `uv run python tools/check_workitem_structure.py --file templates/plan.md` reports no findings, and `uv run python tools/generate_workitem.py --kind plan --source-issue issues/done/20261213-001008_planbase001_baseline-row-shrinking-tool.md --dry-run` writes nothing and prints the same skeleton as before the change.
- AC-4 (`REQ-004`): `git diff --stat` lists no baseline file and no file under `tools/`, and the two gates' exit codes are unchanged (both exit 0).

## Tests
- T-001 (`REQ-003`): `uv run pytest tests/tools/test_generate_workitem.py tests/tools/test_check_skill_size.py tests/tools/test_check_workitem_structure.py -q -p no:randomly` — exit 0. These modules read `templates/plan.md`'s fenced skeleton (`tests/tools/test_generate_workitem.py:44,170`; `tools/check_workitem_structure.py:136-140`) and are the mechanical guard that the guidance edit does not change the generated Plan structure.
- T-002 (`REQ-001`, `REQ-003`): `uv run python tools/check_skill_size.py --headroom templates/plan.md` before and after the edit, reporting both numbers (before: 13879 B, headroom 6601 B).
- T-003 (`REQ-002`): `uv run pytest tests/tools/ -q -p no:randomly` — exit 0, the Issue's request that no test asserting the template's prose break.
- No test is added: the change is one prose bullet in a template, and the existing modules above already assert the only property of that file the tools read.

## Documentation Impact
N/A: no `docs/*.md` change. `tools/TOOL_DESCRIPTIONS.md` is unchanged because no tool's documented behavior changes (`REQ-004`). The rule itself lives in `templates/plan.md`, which is the canonical document for Plan row rules.

## Assumptions
- The owner accepts the recommended placement (`templates/plan.md`) and the recommended wording, per this batch's instruction to proceed with the recommended option for owner-confirmation items. The correction is that the rules list now lives in the template's guidance section, not in the skeleton.
- The added bullet lands outside the ```markdown fence, so `tools/generate_workitem.py` and `tools/check_workitem_structure.py` see an unchanged skeleton.
- `templates/plan.md`'s ceiling stays the default 20480 B; it carries no entry in `tools/check_skill_size_baseline.txt` (`checked in Step 3`).
- `templates/plan.md` is also a target row of `plans/20261214-005404_rowself001_target-rows-self-reference.md` (Issue `rowself001`), frozen in this batch after this Plan: that Plan appends one bullet at the end of the same `Implementation Target Files` rules list, after the `Order rows by implementation sequence` bullet, while this Plan inserts its bullet after the `Record a test, configuration, …` bullet. No bullet is edited by both Plans and no behavior claim overlaps, so the overlap report's finding on `templates/plan.md` is judged compatible and `tools/check_skill_size.py` is re-run after each edit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the sentence at all, or prefers `skills/issue-to-plan/workflow.md` to carry it, as the Issue records (`不明`) | None for the recommended option: `tools/check_skill_size.py --headroom` measures the workflow at 40003 B with 0 B headroom and `rules/tool-gates.md` at 11 B, so neither can host the bullet | Resolved as Design decision `D1` and carried forward as the Plan's placement; reversing it later needs a ceiling raise for the workflow (`tools/check_skill_size.py --update-baseline`) plus a pointer-only edit in `templates/plan.md` | False |
| UNK-02 | Whether the sentence names only the module-size baseline or every checker baseline file, as the Issue records (`不明`) | No repository evidence decides the owner's preferred breadth; the other baseline files under `tools/` (`tools/known_test_failures_baseline.txt`, `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`) record allow-lists with add-only semantics a size sentence does not describe | Resolved as Design decision `D2`: the bullet keeps the size-movement trigger and names the two size baselines by example, with a scope clause for the rest; widening it later is a Plan amendment | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `templates/plan.md` | Modify | Medium (every Plan is written against its guidance; the ```markdown skeleton the tools read is unchanged) | N/A | N/A | not applicable (rsynced) |

## Design
- `D1` — Place the bullet in `templates/plan.md`'s guidance rules list. Evidence: the guidance section is where the row rules have lived since commit `de4f9ecf8`; `skills/issue-to-plan/workflow.md` sits at its 40003 B baseline with 0 B headroom and already defers to the template for row rules; `rules/tool-gates.md` has 11 B. Alternative rejected: the workflow (no headroom, and the rule would then be stated in two places, which the Issue's Out-of-Scope forbids). Rejected: `rules/tool-gates.md` (11 B headroom).
- `D2` — Scope the sentence to size ceilings. The trigger is "a change moves a baselined file's size", the examples are `tools/check_module_size_tools_baseline.txt` and `tools/check_skill_size_baseline.txt`, and the bullet states that the rule applies to a recorded ceiling, so an allow-list baseline (`tools/known_test_failures_baseline.txt`, whose header requires `--add` and the owner's approval) is not tightened by a shrink. Alternative rejected: naming "every checker baseline file" without the scope clause, which would tell a planner to tighten rows the owning tools gate by owner approval.
- `D3` — Keep the change prose-only: no checker behavior, gate row, or exit-code change; the advisory report stays report-only, as the Issue's Constraints require.
- Predictable fallout check (`skills/issue-to-plan/workflow.md` Step 3): skill size — `templates/plan.md` gains roughly 0.5 kB against 6601 B of headroom, no edge file row; pinned counts — no test or tool pins the guidance rules list, and both `tools/check_workitem_structure.py` and `tests/tools/test_generate_workitem.py` read only the fenced skeleton, so no target row; module size, tool inventory, generated blocks — not affected: no Python file, no tool added or removed, no generated-reference domain (`checked in Step 3`).

## Implementation steps
1. **Phase 1: Add the baseline-row rule bullet**
   - [ ] Re-read `templates/plan.md` and locate the `### Implementation Target Files` rules list inside `## Guidance for the sections of the skeleton`, then insert the bullet after the existing "Record a test, configuration, schema, migration, deployment, or documentation file as its own row ..." bullet (`REQ-001`; `templates/plan.md`)
   - [ ] Confirm the new bullet is outside the ```markdown fence and that no `## ` or `### ` heading of the template changed (`REQ-003`; ``templates/plan.md``)
2. **Phase 2: Validate the gate, the generated skeleton, and the untouched files**
   - [ ] Run `uv run python tools/check_skill_size.py --headroom templates/plan.md` and report the headroom against the before number, then `uv run python tools/check_skill_size.py` and `uv run python tools/check_workitem_structure.py --file templates/plan.md` (`REQ-003`; `templates/plan.md`)
   - [ ] Run `uv run pytest tests/tools/test_generate_workitem.py tests/tools/test_check_skill_size.py tests/tools/test_check_workitem_structure.py -q -p no:randomly`, then `uv run pytest tests/tools/ -q -p no:randomly` (`REQ-003`; `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_skill_size.py`, `tests/tools/test_check_workitem_structure.py`)
   - [ ] Run `uv run python tools/generate_workitem.py --kind plan --source-issue issues/done/20261213-001008_planbase001_baseline-row-shrinking-tool.md --dry-run` and confirm nothing is written and the printed skeleton matches the pre-change skeleton (`REQ-003`; `templates/plan.md`)
   - [ ] Run `git diff --stat` and `rg -F "MUST tighten the row" templates/ skills/ rules/ prompts/ routing.md`, and confirm only `templates/plan.md` changed and only it matches (`REQ-002`, `REQ-004`; `templates/plan.md`)
   - [ ] No deploy step applies: no file under `scripts/` or `config/` changes, and `Affected areas` records `not applicable (rsynced)` (`REQ-004`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `templates/plan.md` | Gate (instruction-file size) | `uv run python tools/check_skill_size.py --headroom templates/plan.md` | exit 0, size above 13879 B and below 20480 B with positive headroom (AC-3) |
| `templates/plan.md` | Gate (whole covered set) | `uv run python tools/check_skill_size.py` | exit 0; the four advisory `IMPROVED BASELINE ENTRIES` lines stay advisory and are not tightened here (AC-3, AC-4) |
| `templates/plan.md` | Structure | `uv run python tools/check_workitem_structure.py --file templates/plan.md` | `No findings.` (AC-3) |
| `templates/plan.md` | Regression guard on generated Plans | `uv run pytest tests/tools/test_generate_workitem.py -q -p no:randomly` | exit 0, fenced-skeleton headings unchanged (AC-3) |
| `templates/plan.md` | Dry-run generation check | `uv run python tools/generate_workitem.py --kind plan --source-issue issues/done/20261213-001008_planbase001_baseline-row-shrinking-tool.md --dry-run` | exit 0, no file written, skeleton identical to before the change (AC-3) |
| `templates/plan.md` | Scope check | `git diff --stat` and `rg -F "MUST tighten the row" templates/ skills/ rules/ prompts/ routing.md` | one added bullet, no other file, single match (AC-2, AC-4) |
| `tests/tools/` | Suite | `uv run pytest tests/tools/ -q -p no:randomly` | exit 0 (T-003) |
| repository | Gates for the changed file | `uv run python tools/run_validation_gates.py` | all selected gates Pass |

## Risks
- **Risk**: a planner reads "checker baseline file" as every file ending in `_baseline.txt` and tightens an allow-list baseline that its owning tool gates by owner approval → **Mitigation**: the bullet's trigger is a size movement of a baselined file and its examples are the two size baselines; Design decision `D2` states that allow-list baselines are outside the rule (`REQ-004`).
- **Risk**: the rule drifts into a duplicate of `rules/tool-gates.md` rows 22 and 44 and the two statements disagree later → **Mitigation**: the bullet states which row a Plan must create, not the gate's exit-code behavior; AC-2 requires a single match repository-wide and `rules/tool-gates.md` is a Reference row this Plan must not edit (`REQ-002`).
- **Risk**: the bullet is inserted inside the ```markdown skeleton, changing every generated Plan and breaking the generator tests → **Mitigation**: Phase 1 checks the fence placement and Phase 2 runs `tests/tools/test_generate_workitem.py` plus the `generate_workitem.py --dry-run` comparison (`REQ-003`).
- **Risk**: `templates/plan.md` grows toward its 20480 B ceiling and a later cycle loses the headroom this rule depends on → **Mitigation**: 6601 B of headroom measured at HEAD, the addition is one bullet, and AC-3 requires positive headroom in the same change (`REQ-003`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the baseline-row rule bullet to `templates/plan.md`'s guidance rules list | In Progress | — | — | guidance section, outside the ```markdown fence |
| 2 | Run the size gate, structure check, generator guard, dry-run generation check, and scope checks | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-074920_01_templates_plan.md.md | 1,2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261213-001008_planbase001_baseline-row-shrinking-tool.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-184402
- **Evidence revision**: 0c8d18ddbb92bffab8ed8dcba404fe1dc5d43246
- **Related target files**: `templates/plan.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` and `Implementation Intent` (one bullet in the `Implementation Target Files` rules list); placement corrected to the template's guidance subsection by `templates/plan.md:133-167` at HEAD `37e7517f72` (checked in Step 2) | `templates/plan.md` | 1 | AC-1 | T-002, Validation plan row 1 | Explicit in issue |
| REQ-002 | Issue `Required Changes` ("Do not restate the rule in the workflow") and `Out of Scope`; `skills/issue-to-plan/workflow.md` headroom 0 B measured in Step 3 | `templates/plan.md` | 1, 2 | AC-2 | T-003, Validation plan row 6 | Explicit in issue |
| REQ-003 | Issue `Constraints` (20480 B ceiling) and `Acceptance Criteria`; `check_skill_size.py --headroom` 13879 B / 6601 B and the fenced-skeleton reads in `tests/tools/test_generate_workitem.py:44,170` and `tools/check_workitem_structure.py:136-140` (checked in Step 3) | `templates/plan.md` | 1, 2 | AC-3 | T-001, T-002, Validation plan rows 1-5 | Confirmed by repository evidence |
| REQ-004 | Issue `Constraints` ("No tool behavior, no gate, and no exit-code change") and `Documentation Impact`; `tools/check_module_size_tools_baseline.txt` and `tools/check_skill_size_baseline.txt` measured through both gates at exit 0 (checked in Step 3) | `templates/plan.md` | 2 | AC-4 | T-001, Validation plan rows 2, 6 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-074920 -->
