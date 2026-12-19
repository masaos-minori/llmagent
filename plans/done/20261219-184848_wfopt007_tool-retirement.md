## Goal
- Audit the `tools/*.py` scripts that no skill, rule, routing, project instruction, prompt, doc, hook, CI, deploy, script, or build file names; classify each as keep or retire with evidence; and add a retirement rule next to the existing "Adding a new tool" rule in `routing.md`. No tool is deleted or changed.

## Priority
Low

## Scope
- **In-Scope**: the inventory of unreferenced public tools (recorded in this Plan's procedure notes and final report, presented to the owner); the grouping of overlapping tool families; one new `routing.md` subsection "Retiring a tool" after "Adding a new tool", once the owner approves the rule
- **Out-of-Scope**: deleting, merging, or editing any file under `tools/`; changing `tools/find_tool.py` or the `tools/TOOL_DESCRIPTIONS.md` format; tools that have a reference; `AGENTS.md` Global Rule 7 (touched only if the owner later asks to state the rule there)
- **Dependencies**: N/A: none (no open Issue or Plan covers the tool inventory; the Plans on skill workflows edit no `tools/*.py` file)
  - **Depends on**: N/A: none

## Background
Measured on 2026-12-19 (`tools/[a-z]*.py`; names matched as whole words in `skills`, `rules`, `routing.md`, `AGENTS.md`, `CLAUDE.md`, `prompts`, `docs`, `.pre-commit-config.yaml`, `.github`, `deploy`, `scripts`, `pyproject.toml`, and `tox.ini`, excluding `tools/` itself and `tests/`): 133 public tools, 54 unreferenced; the Plan re-ran this count at plan time with the same result. `tools/TOOL_DESCRIPTIONS.md` is 224,188 B and `uv run python tools/check_tool_descriptions_sync.py` reports no issues.

Names that look batch-specific, with the date of the last commit that touched the file and the number of test files naming it: `close_memo3_docs` (2026-12-15, 0), `close_phase4_cycles` (2026-11-30, 1), `apply_phase4_cycle` (2026-11-30, 2), `remove_memo_lines` (2026-11-27, 1), `fix_rebase_notes_union` (2026-12-18, 0), `rename_audit_slot_tests` (2026-12-06, 0), `apply_audit_hand_decisions` (2026-12-06, 0), and `normalize_audit_capture_tests` (2026-12-06, 0). Overlapping families by name: `close_*` (four), `finalize_*` (two), `fix_procedure_*` (five), and the step-status writers `tools/manage_workitem_stage.py`, `tools/set_step_status_batch.py`, and `tools/set_cycle_rows.py`.

`AGENTS.md` Global Rule 7 ("extract [an operation done three times] into a Python script ... under `./tools/`") and `routing.md` "Adding a new tool" (lines 50-69) describe adding a tool and keeping `tools/TOOL_DESCRIPTIONS.md` in sync. No file under `skills/`, `rules/`, or `routing.md` says how to retire one (`rg -n "retire|deprecat" routing.md AGENTS.md rules/` returns only an unrelated deprecation-interval sentence in `rules/coding.md`). A tool without a reference may still be used through `find_tool.py`, so "unreferenced" does not mean "unused".

Step 2 corrected the Issue on one point: the earlier chat estimate of "about 60 of 181" counted underscore-prefixed helpers; the correct count is 54 of 133 public tools, and the Issue already says so.

## Problem
Every retained script adds a row to `tools/TOOL_DESCRIPTIONS.md` and noise to `find_tool.py` results, and a one-off script with a generic name can be picked by mistake. Without a retirement rule the inventory only grows and nobody can tell which scripts are still wanted.

## Reason for Change
No failure is shown and usage is unproven, so this is Low. It is filed so the inventory question is decided, not left implicit.

## Implementation Intent
Produce the inventory first: for each unreferenced tool record its last use (git history, tests, the document that created it) and classify it keep or retire, marking `keep` whenever usage cannot be ruled out. Group the overlapping families and say whether each could share one entry point. Draft a short retirement rule, present both to the owner, and add the rule to `routing.md` only after approval. Retirement of each approved tool is a follow-up that removes the script, its tests, and its description row together.

## Requirements
- `REQ-001`: the inventory lists every unreferenced public tool (54 at plan time, recomputed in the procedure) with its last commit date, the test files naming it, the document that created it where one exists, and a keep or retire proposal; any tool named by a pre-commit hook, CI job, or `rules/tool-gates.md` mapping is excluded, and a tool whose usage cannot be ruled out is `keep`.
- `REQ-002`: the overlapping families (`close_*`, `finalize_*`, `fix_procedure_*`, and the step-status writers) are grouped, with a statement of whether each could share one entry point; no merge is performed.
- `REQ-003`: after the owner approves, `routing.md` gains a "Retiring a tool" subsection after "Adding a new tool" stating who approves a retirement, what is removed together (script, tests, `tools/TOOL_DESCRIPTIONS.md` row, any gate or hook mapping), and the check that confirms nothing still calls it; `uv run python tools/check_tool_descriptions_sync.py` and `tools/run_validation_gates.py drift` keep passing.
- `REQ-004`: no file under `tools/` changes in this Plan, and no candidate tool is run.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `routing.md` | Modify: add the "Retiring a tool" subsection after "Adding a new tool" (lines 50-69) | The repository describes adding a tool but not retiring one | `REQ-003`; AC-3 | "Adding a new tool" ends at line 69 with the `check_tool_descriptions_sync.py` step; `rg -n "retire|deprecat" routing.md AGENTS.md rules/` returns no retirement rule; `wc -c` reports 12804 B, no ceiling row (checked in Step 3) | no test names this section; gates `tools/check_skills_references.py`, `tools/run_validation_gates.py`, `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | The inventory input; rows change only in follow-up retirements | `REQ-001`, `REQ-002` |
| `tools/find_tool.py` | Shows how a tool without a reference is still discovered | `REQ-001` |
| `rules/tool-gates.md` | Its mappings exclude a tool from the candidate list and define the gate checks the rule must keep passing | `REQ-001`, `REQ-003` |
| `AGENTS.md` | Global Rule 7 and Rule 9, which the retirement rule sits beside | `REQ-003` |
| `tools/check_tool_descriptions_sync.py` | The sync check the retirement rule must keep passing | `REQ-003` |
| `tools/run_validation_gates.py` | The `drift` subcommand the retirement rule must keep passing | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-004`): the inventory covers every unreferenced public tool as recomputed in the procedure, each entry has evidence and a keep or retire proposal, and `git status` shows no change under `tools/`.
- AC-2 (`REQ-002`): each overlapping family has a group entry with a statement on a shared entry point.
- AC-3 (`REQ-003`): the owner's approval of the rule is recorded, the rule is placed once in `routing.md`, and `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` report no failure.
- AC-4 (all): `git diff --name-only` lists only `routing.md`.

## Tests
- No test is added or changed: an audit and a rule, no behavior change (the Issue's Testing Expectations).
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` (AC-3): confirm the rule does not break the sync or the drift gate.

## Documentation Impact
Yes, limited to `routing.md` ("Adding a new tool" gains its retirement counterpart). `AGENTS.md` Global Rule 7 is not changed unless the owner asks for it in a later change.

## Assumptions
- The 54 candidates are a starting set, not proof of non-use: git history and tests give the last-use evidence, and a tool whose use cannot be excluded is `keep`.
- `routing.md` is the Issue's chosen location for the rule; its universal load grows by about 0.6 KB (`UNK-02`).
- Plans for skill workflows (`wfopt001` to `wfopt005`) do not edit `routing.md` except the exception paragraph under "Always load alongside the skill", which this Plan does not touch.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether each candidate is still used ad hoc | No usage record beyond git history | The inventory marks a tool `keep` unless usage can be ruled out; the owner decides each retirement in a follow-up | False |
| UNK-02 | Whether the owner wants a retirement rule at all, an annual audit instead, and the rule's location (`routing.md` adds about 0.6 KB to the universal load; `rules/tool-gates.md` would not) | An owner decision | The procedure presents the inventory and the draft rule and stops for the owner's decision before step 3; the Plan assumes `routing.md` per the Issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `routing.md` | Create | Medium: read on every task, one subsection added | N/A (new) | N/A (new) | not applicable (not rsynced) |

## Design
- Inventory method: list `tools/[a-z]*.py`, drop each name matched whole-word in the locations of the Background, then for each remaining tool take `git log -1 --format=%cs -- <file>`, the test files naming it, and the creating commit or document. Read-only: no candidate is run (a tool may write), only its docstring and history are read.
- Draft rule (to be approved): a tool is retired by an approved change that removes, together, the script, its tests, its `tools/TOOL_DESCRIPTIONS.md` row, and any gate or hook mapping; the change records the evidence of non-use (a `git log -S` and a search of `skills/`, `rules/`, `docs/`, CI, and hooks) and runs `check_tool_descriptions_sync.py` and `run_validation_gates.py drift`.
- Where the inventory lives: the procedure's `## Execution Status` Notes and its final report, because no repository document is named for it by the Issue; the owner may ask for a document in a follow-up.
- Architecture analysis: `N/A: no Python target file`. Dependency graphing: the change list is one row. Historical analysis: churn is in the `Affected areas` table. Operational dependency inspection: `N/A: no service, port, database, or package`. Consumer scan: `not affected`. Predictable fallout (checked in Step 3): module size, `not affected` (no code); skill size, `routing.md` is not a covered file; pinned counts, no test pins routing text; tool inventory, `not affected` (no tool added or removed); generated blocks, none.

## Implementation steps
1. **Phase 1: Inventory (read-only)**
   - [ ] Recompute the unreferenced public tools, gather last use and test references for each, group the overlapping families, and record the table in the procedure's Execution Status Notes and final report; touch no file (`REQ-001`, `REQ-002`, `REQ-004`; `routing.md`)
2. **Phase 2: Owner decision**
   - [ ] Present the inventory and the draft retirement rule to the owner and record the decision; stop and report if the owner declines the rule (`REQ-003`; `routing.md`)
3. **Phase 3: Rule**
   - [ ] After approval, add the "Retiring a tool" subsection to `routing.md` after "Adding a new tool" (`REQ-003`; `routing.md`)
4. **Phase 4: Verification**
   - [ ] Run `check_tool_descriptions_sync.py` and `run_validation_gates.py`, confirm `git status` shows no change under `tools/` and `git diff --name-only` lists only `routing.md`. No deploy step: no `scripts/` or `config/` file changes (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `routing.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/` | Read-only audit check | `git status --short -- tools/` | no line (AC-1) |
| `routing.md` | Sync gate | `uv run python tools/check_tool_descriptions_sync.py` | `No issues found.` (AC-3) |
| `routing.md` | Whole-diff gate | `uv run python tools/run_validation_gates.py` | every applicable gate passes (AC-3) |
| `routing.md` | Diff scope | `git diff --name-only` | only `routing.md` (AC-4) |

- Validation baseline (checked in Step 5): `N/A: no Python target`.

## Risks
- **Risk**: a tool marked `retire` is still used ad hoc → **Mitigation**: the inventory marks `keep` whenever usage cannot be ruled out, nothing is deleted in this Plan, and each retirement is a separate approved change.
- **Risk**: the new rule adds to the universal `routing.md` load → **Mitigation**: the rule is about 0.6 KB, and `UNK-02` lets the owner choose a rules file instead.
- **Risk**: running a candidate to test it modifies files → **Mitigation**: `REQ-004` forbids running any candidate, and AC-1 checks `git status` for `tools/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Build the inventory of unreferenced tools and group the overlapping families | Pending | — | — | |
| 2 | Present the inventory and draft rule to the owner and record the decision | Pending | — | — | |
| 3 | Add the retirement subsection to `routing.md` after approval | Completed | — | 20261219-191736 |  |
| 4 | Run the validation plan commands and confirm the diff scope | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-190517_01_routing.md.md | 1,2,3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-180140_wfopt007_tool-retirement.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-184848
- **Evidence revision**: 7b1d53eb1c0f1871156d20708600ff46d2afbfd0
- **Related target files**: `routing.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 |  | `routing.md` | 1, 2, 3, 4 | AC-3 | N/A |  |
| REQ-001 |  | N/A: verification only, no file row | 1, 4 | AC-1 |  |  |
| REQ-002 |  | N/A: verification only, no file row | 1, 4 | AC-2 |  |  |
| REQ-004 |  | N/A: verification only, no file row | 1, 4 | AC-1 |  |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-190517 -->
