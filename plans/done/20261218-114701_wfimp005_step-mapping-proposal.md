## Goal
- Add a read-only tool, `tools/propose_step_mapping.py`, that prints for one Plan, per `Implementation steps` item, the cited `Implementation Target Files` paths, whether the step is mapped to procedure documents, unmapped, or uncertain, the reason, and the `set-step-status` command to run, and that lists target paths no step modifies as Plan Gap candidates, so the Step 4 mapping decision of `plan-to-implementation-procedure` is reproducible instead of repeated reasoning.

## Priority
Medium

## Scope
- **In-Scope**: the new tool and its stable output (text and JSON); reuse of the step reader and the companion rule that already exist; unit tests with fixture Plans (code step, companion step, check-only step, deploy step, mixed step, uncovered file); a description in Step 4 of `skills/plan-to-implementation-procedure/workflow.md` without growing that file; the tool's rows in `tools/TOOL_DESCRIPTIONS.md`; the size baseline row for the changed workflow file.
- **Out-of-Scope**: applying the statuses (the proposal only prints the command); changing the Step 4 rules; changing `tools/close_procedures_batch.py`, `tools/manage_workitem_stage.py`, or `tools/set_step_status_batch.py`; the single finish command that consumes the proposal (the sibling Issue wfimp006).
- **Dependencies**: The consumer is the single-finish-command Plan (wfimp006), which is ordered after this one and records the dependency itself. The release-unit Plan (wfimp004, archived) said it would reuse the row-to-phase mapping of `tools/append_plan_work_items.py`; this tool reads steps with the reader of `tools/close_procedures_batch.py` and leaves that mapping alone, so nothing is open. The Plans for wfimp006, wfimp007, and wfimp013-style edits touch the same `workflow.md` and `tools/TOOL_DESCRIPTIONS.md`, in other places.

## Background
- Step 4 of `skills/plan-to-implementation-procedure/workflow.md` (lines 412-432) says that only a step that modifies a cited `File Path` is mapped, that a step citing a companion maps to the code row's document, that a step that only runs checks, records a baseline, deploys, or waits is left as it is, that an unclear step is treated as unmapped and reported, and that an uncovered path is a `Plan Gap`. In the flowrev batch (2026-12-17, 20 Plans, 102 documents) the decision was made by hand for each Plan. `tools/manage_workitem_stage.py set-step-status` and `tools/set_step_status_batch.py` apply a decision and do not propose one. `tools/close_procedures_batch.py` lists, without `--plan-steps`, the steps whose cited files all have an archived procedure ("candidate steps", lines 403-411), which is a different question: it runs after the code is written and cannot tell a check-only step.

## Problem
- The mapping is repeated reasoning over one table and its prose; a mistake is caught only by the Plan Gap rule when a file is left uncovered.

## Reason for Change
- Saves reasoning time per Plan and makes the decision reproducible, which the single finish command of wfimp006 needs as its input.

## Implementation Intent
- A new module that reads the Plan once and produces a list of step proposals and a list of uncovered paths, with a text and a JSON rendering of the same list. It reuses `parse_plan_steps` of `tools/close_procedures_batch.py` for the step number, title, and cited target paths, and `target_rows` of `tools/_workitem_markdown.py` for rows and Related Tests. A cited companion test path resolves to its owner code row by the rule `tools/check_plan_target_rows.py` already reports (a test row named by exactly one code row). The verdict follows the Step 4 text: a step is mapped when its checklist items modify a cited file, unmapped when it cites no target path or every item only runs, confirms, records, deploys, or hands off, and uncertain when it mixes both signals, cites a path with no recognizable verb, or cites only a companion with no owner. An uncertain step is never decided: the tool prints the reason and no command.
- The proposed status of a mapped step follows Step 4: `In Progress` when a procedure of this Plan for a cited row exists in `implementations/`, `Completed` when every cited row's procedure is archived in `implementations/done/`, and no command while a cited row has no document yet.

## Requirements
- `REQ-001`: For one Plan the tool prints, per `Implementation steps` item, its number, the cited `Implementation Target Files` paths, the verdict (`mapped`, `unmapped`, or `uncertain`), the reason, and for a mapped step with a determinable status the exact `uv run python tools/manage_workitem_stage.py set-step-status plan {plan} --step {N} {status}` command.
- `REQ-002`: A step whose text mixes a modification with a check, cites a path without a recognizable verb, or cites only a companion path that no code row owns is reported `uncertain` with the reason, and no command is printed for it.
- `REQ-003`: A target path that is neither a companion nor cited by any mapped step is reported as `Plan Gap candidate: no Implementation step modifies {path}`; the exit status is 0 when no step is uncertain and no path is uncovered, 1 otherwise, 2 on a usage error.
- `REQ-004`: The output has a stable `--format json` rendering (a list of step objects with `step`, `verdict`, `cited`, `owners`, `reason`, `status`, `command` and a list `gaps`) that the finish command can import as a Python function result, and a text rendering whose lines start with `step`, `gap`, or `summary`.
- `REQ-005`: The tool writes nothing: no Plan edit, no file creation, no git command.
- `REQ-006`: Unit tests cover a code step, a companion step, a check-only step, a deploy step, a mixed step, an uncovered file, the status choice, and the stable JSON shape.
- `REQ-007`: Step 4 names the tool and its three verdicts without making the file larger, and `tools/TOOL_DESCRIPTIONS.md` gains the tool's index row and detail row.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Create: the read-only proposal tool and its importable function | No tool proposes the Step 4 mapping; `tools/close_procedures_batch.py` lists "candidate steps" only after procedures are archived and cannot tell a check-only step | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; AC-1, AC-2, AC-3, AC-4, AC-5 | `parse_plan_steps` at `tools/close_procedures_batch.py:221` returns `PlanStep(number, title, cited)` with only backticked tokens that are target paths; `check_step_marking` at line 242 and the candidate list at lines 403-411 answer the later question; `tools/check_plan_target_rows.py:41-56` holds the companion rule; `target_rows` at `tools/_workitem_markdown.py:256` (checked in Step 3) | `tests/tools/test_propose_step_mapping.py` | Verified |
| `tests/tools/test_propose_step_mapping.py` | Create: fixture Plans for each step kind, the status choice, the exit codes, the JSON shape, and the no-write check | A new tool needs its own test module; `tests/tools/test_close_procedures_batch.py` is the pattern for fixture Plans | `REQ-006`; AC-6 | `tests/tools/test_close_procedures_batch.py` builds Plan fixtures under `tmp_path` and `tests/conftest.py` puts `tools/` on `sys.path` (checked in Step 3) | itself | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: in Step 4, name the tool and its verdicts, replacing existing words so the file does not grow | Step 4 (lines 412-432) describes the mapping decision in prose with no tool | `REQ-007`; AC-7 | The mapping paragraph at lines 412-428; `uv run python tools/check_skill_size.py --headroom` reports 33891 B, ceiling 33891 B, headroom 0 B (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: tighten the `workflow.md` row of `skills/plan-to-implementation-procedure` to the size after the edit | A change that moves a baselined file's size must move its row in the same change (`templates/plan.md` target-file rules); a shrink must tighten it | `REQ-007`; AC-7 | Row `skills/plan-to-implementation-procedure/workflow.md	33891` at line 31 (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the tool's index row and detail row | `tools/check_tool_descriptions_sync.py` requires a row for each `tools/*.py` | `REQ-007`; AC-8 | Index rows near line 241 and detail rows near line 405 hold the neighboring step and close tools; the file is not under the skill size gate (checked in Step 3) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/close_procedures_batch.py` | Owns `PlanStep`, `parse_plan_steps`, `check_step_marking`, and the candidate-step report the new tool must not duplicate; it is not modified | `REQ-001`, `REQ-002` |
| `tools/check_plan_target_rows.py` | Holds the companion rule (a test row named by exactly one code row, a row's own path never makes it its own companion); the new tool reuses the rule and does not modify it | `REQ-001`, `REQ-002` |
| `tools/_workitem_markdown.py` | `target_rows` and `TargetRow` (`seq`, `path`, `tests`) | `REQ-001` |
| `tools/manage_workitem_stage.py` | `cmd_set_step_status` (line 593) fixes the command shape the proposal prints; read only | `REQ-001` |
| `tools/set_step_status_batch.py` | The batch applier whose record format a later consumer may use; read only | `REQ-004` |
| `tools/append_plan_work_items.py` | `parse_phase_citations` is the other step reader; the tool does not use it (it needs only the cited target paths per step) | `REQ-001` |
| `plans/done/20261216-202422_flowrev001_merge-artifact-ops-module.md` | Real Plan whose Execution Status shows the hand decision (steps 1-4 `In Progress`, step 5 `Pending`) used as acceptance evidence | `REQ-001`, AC-1 |

## Acceptance Criteria
- AC-1 (`REQ-001`): On at least five Plans of `plans/done/20261216-2*flowrev*` whose Execution Status still holds a `Pending` row, every step the hand decision advanced is proposed `mapped` or `uncertain`, and every step it left `Pending` is proposed `unmapped` or `uncertain`; no confident verdict contradicts the recorded decision, and each difference is listed with its cause in the implementation report instead of being hidden.
- AC-2 (`REQ-002`): A step mixing a modification and a check, a step citing a path without a recognizable verb, and a step citing a companion no code row owns are reported `uncertain` with a reason and no command.
- AC-3 (`REQ-003`): A target path that no mapped step modifies and that is not a companion is printed as a Plan Gap candidate, and the exit status is 1; a Plan with none and no uncertain step exits 0.
- AC-4 (`REQ-001`, `REQ-004`): The JSON rendering has the documented keys for every step and a `gaps` list, and the text rendering has `step`, `gap`, and `summary` lines only.
- AC-5 (`REQ-005`): A run over a Plan changes no file (the test compares a hash of the Plan and of the tree before and after) and starts no git command.
- AC-6 (`REQ-006`): The fixtures for a code step, a companion step, a check-only step, a deploy step, a mixed step, and an uncovered file each have a test that fails when the matching rule is removed.
- AC-7 (`REQ-007`): Step 4 names `tools/propose_step_mapping.py` and its three verdicts, `wc -c` of the workflow file is not larger than 33891 B, and the baseline row equals the new size; `uv run python tools/check_skill_size.py` reports no new violation.
- AC-8 (`REQ-007`): The tool has an index row and a detail row in `tools/TOOL_DESCRIPTIONS.md` and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: a Plan with a code row whose step edits it, the proposal prints `mapped`, the cited path, and the exact `set-step-status` command with `In Progress` when only an active procedure exists and `Completed` when every cited row's procedure is archived; with no document no command is printed and the reason says so.
- `REQ-001`: a step citing a test row that one code row names as `Related Tests` is mapped to that code row's owner and lists it in `owners`.
- `REQ-001`: a step whose checklist items all begin with a check or deploy verb (`Run`, `Confirm`, `Verify`, `Record`, `Hand off`) and cite a target path is `unmapped`; a step that cites no target path is `unmapped`.
- `REQ-002`: a step with an item that edits a file and an item that runs a gate is `uncertain`; a step citing a path with an item that starts with an unlisted verb is `uncertain`; a step citing only an orphan companion is `uncertain`.
- `REQ-003`: a Plan whose row is cited by no mapped step prints the gap line and exits 1; a Plan with every row covered exits 0.
- `REQ-004`: the JSON output parses and holds the keys; a second run prints identical bytes.
- `REQ-005`: the Plan file and the directory listing are unchanged after a run; a Plan without `## Implementation steps` exits 2 with a message.

## Documentation Impact
- `N/A: no docs/*.md describes the procedure workflow tools`; the documentation change is Step 4 of the skill workflow and the two `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-007`), as the Issue's Documentation Impact states.

## Assumptions
- The Step 4 rule already answers the Issue's open question: "if you cannot tell whether a step modifies a file, treat it as unmapped", and a step "that modifies a cited `File Path`" is mapped. A step that both runs checks and edits a file therefore modifies a cited file, but the Issue forbids deciding for the operator when the text is ambiguous, so the tool reports it `uncertain` with the rule quoted in the reason; the owner of the workflow may later switch the mixed case to `mapped` in one constant.
- The verb lists are a heuristic over the first words of each checklist item and over modification verbs inside the item; they are data in one module-level tuple so the unit tests pin them and a later change edits one place. The tool never writes and never decides an unrecognized text.
- `In Progress` versus `Completed` is read from where the cited rows' procedures are (`implementations/` or `implementations/done/`, matched by `Source plan`), because Step 4 distinguishes "newly generated this cycle" from "already implemented", and the location is the only mechanical signal of it.
- Overlap judgment (Step 8b): the finish-command Plan (wfimp006) and the citation drift Plan (wfimp007) edit the same `workflow.md` (Step 4 and Step 3a) and `tools/TOOL_DESCRIPTIONS.md`; the edits are in different paragraphs and rows, so the designs are compatible, and the size ceiling is the shared constraint: each Plan keeps its net change to the workflow file at or below zero bytes and records its own baseline row.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner of the workflow wants a step that both edits a cited file and runs checks to be `mapped` instead of `uncertain` | The Step 4 rule says "modifies a cited file" is mapped; the Issue asks to confirm with the workflow owner | Ship the conservative `uncertain` verdict and record the owner's decision as a change of one constant | False |
| UNK-02 | How many of the 20 flowrev Plans' steps the verb heuristic leaves `uncertain` | Not measured; the hand decisions are recorded only as statuses | Measure on five or more archived Plans during the implementation and report the counts; an excess of `uncertain` is a heuristic defect to fix in the tool | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/propose_step_mapping.py` | Create | Low: a new read-only tool with one importer to come (wfimp006) | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_propose_step_mapping.py` | Create | Low: one new test module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: loaded by every procedure run; the paragraph is reworded, not removed, and the file has no size headroom | 19 | High (98% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: one row | 14 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | 140 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B: five target rows (two created files). The tool has no public runtime interface; the importable function `propose(plan_path) -> Proposal` is a tool-level contract for wfimp006.
- Chosen approach: one module of four small functions: read the Plan (steps, rows, owners), classify one step (pure function over a `PlanStep` and the step's item lines), choose the status from the document locations, and render. `classify` returns `(verdict, reason)`; the render functions only format. `parse_plan_steps` returns the title and cited paths but not the checklist lines, so the tool reads the item lines of each step from the same `Implementation steps` section with the same numbering rule and does not change `tools/close_procedures_batch.py`.
- Alternatives not chosen: (a) a `--propose` mode of `close_procedures_batch.py`: that tool is the verified close, it runs after code is written, and it is 19959 B of the 32768 B gate, so adding a second concern worsens its single purpose; (b) a subcommand of `manage_workitem_stage.py`: the Issue marks it read-only and that module is 25960 B and imports git; (c) deciding mixed steps as `mapped`: the Issue forbids deciding when the text is ambiguous.
- Compatibility: no existing tool, CLI, or test changes; the only edits to existing files are the Step 4 wording, one baseline row, and two table rows.
- Predictable fallout check (checked in Step 3): module size: the new tool is expected near 10 KB, far under the 32768 B gate, so no split row; skill size: `workflow.md` has 0 B headroom, so the Step 4 edit replaces words and must end at or below 33891 B, and its baseline row is target row 4; pinned counts: `rg "TOOL_DESCRIPTIONS|propose" tests/` finds only the sync checker, which reads the rows, not a count; tool inventory: a new `tools/*.py` needs the index row and the detail row (target row 5); generated blocks: none.
- Consumer scan: not applicable, no symbol is renamed or removed.
- Validation baseline (checked in Step 5): both Python targets are new, so `radon`, `vulture`, and `bandit` have no existing target to measure and the baseline is recorded as `N/A: no existing Python target`; the new files are measured in Phase 4. diff-cover reads `scripts/` only and no `scripts/` file changes, so its baseline is `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: The tool**
   - [ ] Create `tools/propose_step_mapping.py` with the step reader, the classifier, the status chooser, the gap list, and the two renderings (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; `tools/propose_step_mapping.py`)
2. **Phase 2: Tests**
   - [ ] Create `tests/tools/test_propose_step_mapping.py` with the fixture Plans and the checks listed in Tests; confirm each classification test fails when its rule is removed (`REQ-006`; `tests/tools/test_propose_step_mapping.py`)
3. **Phase 3: Documentation**
   - [ ] In Step 4 of `skills/plan-to-implementation-procedure/workflow.md`, name the tool and its verdicts by rewording the mapping paragraph without adding bytes (`REQ-007`; `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] Set the `workflow.md` row of `tools/check_skill_size_baseline.txt` to the new size (`REQ-007`; `tools/check_skill_size_baseline.txt`)
   - [ ] Add the index row and the detail row for the tool (`REQ-007`; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan commands, including the proposal over five archived flowrev Plans compared with their recorded statuses. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-001`, `REQ-006`; `tools/propose_step_mapping.py`, `tests/tools/test_propose_step_mapping.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_propose_step_mapping.py` | Unit | `uv run pytest tests/tools/test_propose_step_mapping.py -v` | All pass; each classification test fails when its rule is removed |
| `tools/propose_step_mapping.py` | Static | `uv run ruff format` and `uv run ruff check` on both new files, `uv run mypy tools/propose_step_mapping.py`, `uv run bandit tools/propose_step_mapping.py`, `uv run radon cc tools/propose_step_mapping.py -s`, `uv run vulture tools/propose_step_mapping.py --min-confidence 80` | No findings; no function above B (9) |
| `tools/propose_step_mapping.py` | Smoke on live data | Run the tool over five Plans of `plans/done/20261216-2*flowrev*` (`flowrev001`, `flowrev002`, `flowrev003`, `flowrev005`, `flowrev018`) and compare with their Execution Status rows | No confident verdict contradicts a recorded decision; differences and the `uncertain` counts are reported |
| `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md` | Consistency | `wc -c skills/plan-to-implementation-procedure/workflow.md`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skills_references.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of the new files) | Size at or below 33891 B and equal to the baseline row; exit 0 |

## Risks
- **Risk**: The verb heuristic mislabels a step and an operator trusts it → **Mitigation**: the tool prints no command for an uncertain step, never writes, and states the reason of each verdict; the acceptance measurement on five archived Plans reports every difference; likelihood medium, impact low (an operator still reads Step 4).
- **Risk**: `workflow.md` has 0 B of headroom, so a wording that grows the paragraph fails the size gate → **Mitigation**: the step replaces words, and the baseline row is its own target row so a shrink is tightened in the same change.
- **Risk**: The step reader duplicates `parse_plan_steps` item parsing and drifts from it → **Mitigation**: the tool reuses `parse_plan_steps` for number, title, and cited paths and reads only the item lines itself; a test builds one Plan and compares the two readers' step numbers and cited paths.
- **Risk**: wfimp006 later parses the text output instead of using the function → **Mitigation**: the JSON shape and the function result are specified as the contract (`REQ-004`) and pinned by a test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/propose_step_mapping.py` | Completed | — | 20261218-124502 |  |
| 2 | Create `tests/tools/test_propose_step_mapping.py` | Completed | — | 20261218-124502 |  |
| 3 | Update Step 4 of `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, and `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-124502 |  |
| 4 | Verify all five files | Completed | — | 20261218-124502 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-120256_01_tools_propose_step_mapping.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261218-120256_03_skills_plan-to-implementation-procedure_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-120256_04_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-120256_05_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195116_wfimp005_step-mapping-proposal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-114701
- **Evidence revision**: 08344ee7dd787da150656b417d763ba094c49f5a
- **Related target files**: `tools/propose_step_mapping.py`, `tests/tools/test_propose_step_mapping.py`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Implementation Intent, Required Changes, Acceptance Criteria; `tools/close_procedures_batch.py:221-262`, workflow.md Step 4 lines 412-428 | `tools/propose_step_mapping.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/tools/test_propose_step_mapping.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes (flag uncertain steps), Constraints, Unresolved Questions; workflow.md Step 4 line 417 | `tools/propose_step_mapping.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/tools/test_propose_step_mapping.py` | Derived from confirmed evidence |
| REQ-003 | Issue: Acceptance Criteria (Plan Gap candidate); workflow.md Step 4 line 422 | `tools/propose_step_mapping.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/tools/test_propose_step_mapping.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes (stable format for the finish command) | `tools/propose_step_mapping.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-005 | Issue: Constraints (read-only), Acceptance Criteria (writes nothing) | `tools/propose_step_mapping.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-006 | Issue: Testing Expectations | `tests/tools/test_propose_step_mapping.py` | 2, 4 | AC-6 | `tests/tools/test_propose_step_mapping.py` | Explicit in issue |
| REQ-007 | Issue: Required Changes, Documentation Impact; `tools/check_skill_size_baseline.txt:31` | `skills/plan-to-implementation-procedure/workflow.md` | 3 | AC-7 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue: Required Changes, Documentation Impact; `tools/check_skill_size_baseline.txt:31` | `tools/check_skill_size_baseline.txt` | 3 | AC-7 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue: Required Changes, Documentation Impact; `tools/check_skill_size_baseline.txt:31` | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-8 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-120256 -->
