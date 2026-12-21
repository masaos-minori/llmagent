## Goal
- Record a triaged disposition for each of the three procedure-cycle aids the Issue flags: retire `tools/check_procedure_target_existence.py` (a live tool already reports the same condition), keep `tools/remove_list_lines.py` with a description that no longer leans on one work-list file, and keep `tools/set_cycle_rows.py` with its originating plan identified.

## Priority
Low

## Scope
- **In-Scope**: the three named tools, their `tools/TOOL_DESCRIPTIONS.md` rows and a new `Tool lifecycle` disposition record; one new companion test file for the kept-and-edited `remove_list_lines.py`
- **Out-of-Scope**: the audit conversion tools (issue `auditret001`); the other ten kept aids; wiring any aid into a skill or gate (the reason `D5` gave); editing any archived Plan
- **Dependencies**: Related decision to the `auditret001` triage (same kind of maintainer question, separate file list); no ordering dependency, the two file sets are disjoint. Related to `set_cycle_rows.py`'s originating plan amem008, which is archived (facts recorded in Background)

## Background
- Decision `D5` of `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` kept 13 unreferenced procedure-cycle tools unwired; `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` kept them again.
- Comparison runs on three procedure documents (the Issue's AI Implementation Instruction; the Issue's example plus two further ones, run 2026-12-21 at HEAD `6177a79e2`):
  - `implementations/done/20261220-113807_03_tools_close_phase4_cycles.py.md` (deleted target): the existence tool prints `targettools/close_phase4_cycles.py: exists=False ... MISMATCH` and `test  tests/tools/test_close_phase4_cycles.py: exists=False ... MISMATCH`, exit `0` in every case; `detect_stale_references.py` (default invocation) reports `source_missing: Source file does not exist: tools/close_phase4_cycles.py`, exit `1`.
  - `implementations/done/20261220-205635_02_scripts_agent_commands_registry.py.md` (live target): existence tool `exists=True ... OK`; `detect_stale_references.py` "not stale", exit `0`. Agreement again.
  - Record: the outputs agree in every case for the target-file condition. The existence tool adds only per-claim companion lines, which `detect_stale_references.py` skips when the target is missing (it returns at the `source_missing` finding, `tools/detect_stale_references.py:604-607`), but each companion has its own procedure document that the gate checks, so the condition is not lost.
- Fact (defect): the existence tool's target line has no separator between label and path (`targettools/...`); the keep-or-retire question decided retirement, so the defect is not fixed (recorded here instead).
- Fact (whole-word search at HEAD): `check_procedure_target_existence` appears only in its own file, its `tools/TOOL_DESCRIPTIONS.md` row (`:229`), and archived Plan/issue records (`plans/done/20261213-104306_*`, `plans/done/20261220-112906_*`); no skill, rule, doc, hook, CI, or test names it. `git log -S` shows five commits: the addition `e41fa7e55` (2026-12-04) and four docs/plan records. `tools/find_tool.py "procedure target existence"` prints "no match".
- Fact (plan identification, the Issue's Unresolved Question 1): `tools/set_cycle_rows.py` was added 2026-12-05 in `278c1d7a1` during execution of the amem008 Plan `plans/done/20261204-210831_amem008_legacy-memory-removal.md` (archived, therefore finished; commits `72d6ce31d` and `f6dc20429` of the same window added and recorded the execution rows of its 84 procedures). Its `--memo` default is `memo3.md`.
- Drift found while verifying the Issue: the Issue's claim that no `memo3.md` exists is no longer exact — `memo3.md` is present at the repository root but untracked (a rotated owner-maintained work list). `tools/remove_list_lines.py` was added 2026-12-10 in `994545a85` (auditsql006 Phase 4); only its docstring names `memo3.md` as an example; the `tools/TOOL_DESCRIPTIONS.md` row (`:249`) already describes the tool generically.
- Owner instruction basis: the source memo directs owner-decision items to proceed with the recommended option; the recommendations applied here are the Issue's own (retire the existence tool, keep `remove_list_lines.py` with a generic description, keep `set_cycle_rows.py` after identifying its plan).

## Problem
Three kept tools carry no recorded reason that matches the repository: one duplicates a live gate tool, one is documented around a work-list file that rotates, and one has an unidentified originating plan. Each unrecorded keep reopens the same examination in every inventory run.

## Reason for Change
A recorded decision per tool ends the repeated re-examination in the `Tool lifecycle` inventory (`rules/pipeline.md` "Retiring a tool" requires the evidence and the same-change row removal for the retirement).

## Implementation Intent
Apply the three dispositions in one change: delete `tools/check_procedure_target_existence.py` together with its `tools/TOOL_DESCRIPTIONS.md` row; rewrite the `remove_list_lines.py` docstring so its example is "an owner-maintained work-list file" instead of one named file and add a companion test that pins the already-documented behavior; keep `set_cycle_rows.py` unchanged and record its amem008 origin and keep reason in the `Tool lifecycle` section.

## Requirements
- `REQ-001`: `tools/check_procedure_target_existence.py` is retired per `rules/pipeline.md` "Retiring a tool": script and `tools/TOOL_DESCRIPTIONS.md` row removed in the same change; no live reference remains by whole-word search (only archived Plan/issue records); `check_tool_descriptions_sync.py` and `run_validation_gates.py drift` pass; the non-use evidence recorded is the Step 3 whole-word search and `git log -S` run in Background.
- `REQ-002`: `tools/remove_list_lines.py` is kept with its docstring generalized (no named work-list file; behavior, usage, and exit codes unchanged) and gains a companion test file pinning the documented behavior: exact-line removal, a missing name reported with exit `1`, other lines and order preserved, single trailing newline.
- `REQ-003`: `tools/set_cycle_rows.py` is kept unchanged; its originating plan is recorded as amem008 (`plans/done/20261204-210831_amem008_legacy-memory-removal.md`, archived/finished) with the keep reason "general cycle maintenance aid, kept unwired under rule R2".
- `REQ-004`: All three dispositions with reasons are recorded in the `Tool lifecycle` section of `tools/TOOL_DESCRIPTIONS.md` and in this Plan (the Issue's first Acceptance Criterion).
- `REQ-005`: The comparison-run record (Background) states whether the two tools' outputs differ on any of the three procedure documents (they agree on the target-file condition; the existence tool adds companion lines and always exits `0`).
- `REQ-006`: No tool is wired into a skill, gate, or hook mapping by this Plan (the Issue's Constraint); the ten other kept aids are untouched.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_procedure_target_existence.py` | Delete | A live gate tool reports the same condition; the tool has no test, no caller, and an output defect; the owner decision is retirement | REQ-001, REQ-004; AC-001 | Whole-word search and `git log -S` results in Background (all checked in Step 3 at HEAD `6177a79e2`); file 3199 B | none (removed with the tool) | Verified |
| `tools/remove_list_lines.py` | Modify: generalize the docstring example only | The docstring names one rotating owner work-list file (`memo3.md`); the tool itself is generic and is kept | REQ-002; AC-002 | Docstring at `tools/remove_list_lines.py:4-5` names `memo3.md`; `tools/TOOL_DESCRIPTIONS.md:249` row already generic; file 2690 B (checked in Step 3) | `tests/tools/test_remove_list_lines.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: remove the `check_procedure_target_existence.py` Index row; align the `remove_list_lines.py` row with the generalized docstring; add one `Tool lifecycle` paragraph recording the three dispositions with reasons | The retirement requires the row in the same change, and the Issue requires the decision record in this file | REQ-001, REQ-002, REQ-003, REQ-004; AC-001, AC-003 | Rows at `:229`, `:249`; `Tool lifecycle` section at `:61-75` records prior triage dispositions; file 214028 B (checked in Step 3) | `tools/check_tool_descriptions_sync.py` gates the row/file agreement | Verified |
| `tests/tools/test_remove_list_lines.py` | Create new companion test file; the Issue requires tests for a kept-and-changed tool and none exists | REQ-002; AC-002 | No companion exists today (`tests/tools/` listing in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/pipeline.md` | "Retiring a tool" (`:31-38`): same-change removal list, evidence, sync and drift runs, and the find_tool caveat this Plan answers with the owner decision | REQ-001 |
| `tools/detect_stale_references.py` | The comparison partner: target extraction and the early `source_missing` return (`:596-607`) that explains the companion-line difference | REQ-005 |
| `implementations/done/20261220-113807_03_tools_close_phase4_cycles.py.md`, `implementations/done/20261220-205635_02_scripts_agent_commands_registry.py.md` | The two further procedure documents the comparison runs used | REQ-005 |
| `plans/done/20261204-210831_amem008_legacy-memory-removal.md` | The identified origin plan of `set_cycle_rows.py`; its archived state is the keep evidence | REQ-003 |

## Acceptance Criteria
- `AC-001` (REQ-001): `tools/check_procedure_target_existence.py` and its `tools/TOOL_DESCRIPTIONS.md` row are gone; a whole-word search returns only archived Plan/issue records and this Plan; `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py drift` exit `0`.
- `AC-002` (REQ-002): `uv run pytest tests/tools/test_remove_list_lines.py` passes; `grep -n memo3 tools/remove_list_lines.py` is empty; usage and exit codes are unchanged from the docstring.
- `AC-003` (REQ-003, REQ-004): the `Tool lifecycle` section names the retirement (with the overlap reason) and both keeps (with reasons, including amem008 for `set_cycle_rows.py`), and this Plan records the same.
- `AC-004` (REQ-005): the Background comparison record lists all three procedure documents and states the agreement result.
- `AC-005` (REQ-006): no skill, rule, hook, or gate mapping is changed by the diff; `uv run python tools/run_validation_gates.py` (fast) passes with the same selections as the pre-change run.

## Tests
- New `tests/tools/test_remove_list_lines.py` (unit, tmp files): exact `- NAME` and bare `NAME` removal; unmatched name reported and exit `1` with found lines still removed; unrelated lines keep order and content; single trailing newline. These pin existing documented behavior, so they pass before and after the docstring-only edit (no behavior change to fail first on).
- Targeted run: `uv run pytest tests/tools/test_remove_list_lines.py`.
- Retirement checks: whole-word search, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py drift` (the Issue's Testing Expectations).
- `uv run python tools/run_validation_gates.py` (fast) after the change; `ruff` and `mypy` on `tools/remove_list_lines.py` and the new test file.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md`: removed row, aligned row, and the `Tool lifecycle` disposition paragraph. No `docs/*.md` change (the Issue records no documentation requirement beyond the description file).

## Assumptions
- The owner decision follows the source memo's instruction to proceed with the recommended option: retire the existence tool, generalize `remove_list_lines.py`, keep `set_cycle_rows.py` (the Issue's own recommendations).
- `find_tool.py` discoverability does not force a keep here: the maintainer decision recorded by this Plan is the confirmation `rules/pipeline.md` asks for, and the tool is re-creatable from git (`git revert` of the removal commit).
- The `Tool lifecycle` historical run paragraphs (13 kept aids, recorded inventory runs) stay as written; the new paragraph states that one of the 13 kept aids is retired by this triage.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer used the existence tool by hand (Issue Unresolved Question 2) | No usage record exists anywhere | Resolved: decided by the owner-recommended-option instruction recorded in Assumptions; the tool is restorable via git | False |
| UNK-02 | Whether the two tools' outputs differ on further procedure documents (Issue AI Implementation Instruction) | None remaining: two further documents were run in Step 3 (Background) | Resolved by the comparison record (AC-004) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_procedure_target_existence.py` | Delete | Low: no caller or gate references it | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/remove_list_lines.py` | Modify | Low: docstring-only change | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium: description file every tool gate reads | 143 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_remove_list_lines.py` | Create | Low: new tests | N/A: no history | N/A: no history | not applicable (rsynced) |

## Design
Path A classification: four target rows (the kept-unchanged `set_cycle_rows.py` is decided evidence, not a change target), all dispositions verified directly in Step 3 with the recorded comparison runs, whole-word search, and git evidence.

- Retirement mechanism: `git rm` is not used by policy here — the file is deleted in the working tree and the commit records it; the row removal lands in the same commit as the file removal per `rules/pipeline.md` `:33-34`. Evidence sentence for non-use goes into the `Tool lifecycle` paragraph.
- Overlap judgment (Step 8b): the Frozen Plan `auditret001` (`plans/done/20261221-072800_auditret001_audit-tools-retire.md`) also modifies `tools/TOOL_DESCRIPTIONS.md`. Judged compatible: it removes the audit-conversion tool rows and its own lifecycle paragraph, this Plan touches the `check_procedure_target_existence` row, the `remove_list_lines` row, and adds a separate lifecycle paragraph; the row sets are disjoint and the lifecycle section takes independent appended paragraphs. No ordering dependency is created.
- `set_cycle_rows.py` keep rationale: its originating plan is finished, but the tool is general (cycle-scoped row writer + archive step, `update_status_table` based) and was already kept unwired under rule R2 by the `toolinv001` triage; the amem008 attribution removes the "written for one plan" doubt rather than making the tool batch-specific.
- `remove_list_lines.py` wording: replace "A running work list (for example `memo3.md`)" with a named-file-free phrase ("An owner-maintained Markdown work-list file at the repository root"), keeping every other docstring sentence; the `TOOL_DESCRIPTIONS.md` row already matches this scope and is only re-read for agreement.
- Predictable fallout check (Step 3): module size gates — `remove_list_lines.py` 2690 B, new test file small, all under limits; `tools/TOOL_DESCRIPTIONS.md` is not a measured module; pinned counts — no test pins the tool count in `tools/` other than `check_tool_descriptions_sync.py`, which this change keeps in agreement; skill size `not affected`; generated blocks `not affected`. The `set_cycle_rows.py` `--memo` default `memo3.md` stays: `memo3.md` exists at HEAD (untracked, owner-maintained), so the default is functional, and changing it is out of the recorded decision.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).

## Implementation steps
1. **Phase 1: Retirement**
   - [ ] Delete `tools/check_procedure_target_existence.py` and its `tools/TOOL_DESCRIPTIONS.md` row in the same change; record the non-use evidence (`REQ-001`; File Path `tools/check_procedure_target_existence.py`, `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run whole-word search, `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py drift` (`REQ-001`, `AC-001`; verification)
2. **Phase 2: Kept-tool wording and test**
   - [ ] Generalize the `remove_list_lines.py` docstring example (`REQ-002`; File Path `tools/remove_list_lines.py`)
   - [ ] Add `tests/tools/test_remove_list_lines.py` pinning the documented behavior and run `uv run pytest tests/tools/test_remove_list_lines.py` (`REQ-002`, `AC-002`; File Path `tests/tools/test_remove_list_lines.py`)
3. **Phase 3: Disposition records and verification**
   - [ ] Add the `Tool lifecycle` paragraph recording the retirement and both keeps with reasons; re-read the `remove_list_lines.py` row for agreement (`REQ-003`, `REQ-004`; File Path `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/remove_list_lines.py`, and `uv run python tools/run_validation_gates.py` (fast) (`REQ-005`, `REQ-006`; AC-004, AC-005; verification)
   - N/A deploy step: no `scripts/` or `config/` change, so `skills/deploy/SKILL.md` hand-off does not apply.

### Release units
N/A: no release unit (each phase validates alone: Phase 1 by the sync and drift gates, Phase 2 by its own test run, Phase 3 by the fast gate)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_procedure_target_existence.py` retirement | Gate | whole-word search over `tools/ scripts/ rules/ skills/ docs/ tests/`; `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py drift` | Search hits only archived Plan/issue records and this Plan; both checks exit `0` |
| `tests/tools/test_remove_list_lines.py` | Unit | `uv run pytest tests/tools/test_remove_list_lines.py` | All tests pass |
| `tools/remove_list_lines.py` | Static | `grep -n memo3 tools/remove_list_lines.py`; `uv run ruff format`; `uv run ruff check`; `uv run mypy tools/remove_list_lines.py` | grep empty; static checks clean |
| `tools/TOOL_DESCRIPTIONS.md` | Gate | `uv run python tools/check_tool_descriptions_sync.py` | Exit `0` (rows agree with the live directory) |
| Whole repository | Fast gate | `uv run python tools/run_validation_gates.py` | Same selections and `Pass` as the pre-change run |

## Risks
- **Risk**: retiring the existence tool removes the only per-claim companion listing → **Mitigation**: each companion has its own procedure document checked by `detect_stale_references.py` at Step 2 of `skills/code-implementation/workflow.md`, so the condition is covered by the gate; the tool is restorable with `git revert` (`rules/pipeline.md` `:38`).
- **Risk**: the disposition paragraph grows `tools/TOOL_DESCRIPTIONS.md` and confuses the historical inventory records → **Mitigation**: the paragraph is appended after the existing records and states explicitly which of the 13 kept aids is retired; historical run text is not edited (Assumptions).
- **Risk**: the new tests pin behavior that the docstring edit accidentally changes → **Mitigation**: the edit is docstring-only (Assumptions boundary); the tests run against the post-edit file and pass unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retirement (file + row + sync/drift) | Completed | — | 20261221-164138 |  |
| 2 | Kept-tool wording and test (`remove_list_lines.py` + companion) | Completed | — | 20261221-164138 |  |
| 3 | Disposition records and verification (lifecycle paragraph + gates) | Completed | — | 20261221-164138 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-115257_01_tools_check_procedure_target_existence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-115257_02_tools_remove_list_lines.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-115257_03_tools_TOOL_DESCRIPTIONS.md.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-115257_04_tests_tools_test_remove_list_lines.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-122355_procaid001_procedure-aid-overlap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-080115
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: `tools/check_procedure_target_existence.py`, `tools/remove_list_lines.py`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_remove_list_lines.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes and Constraints (retire per pipeline rule; deletion confirmation) | `tools/check_procedure_target_existence.py` | 1 | AC-001 | N/A | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria (recorded decision per tool in Plan and description file) | `tools/check_procedure_target_existence.py` | 1 | AC-001 | N/A | Explicit in issue |
| REQ-002 | Issue Implementation Intent and Required Changes (keep with corrected description; tests if kept and changed) | `tools/remove_list_lines.py` | 2 | AC-002 | `tests/tools/test_remove_list_lines.py` | Explicit in issue |
| REQ-001 | Issue Required Changes and Constraints (retire per pipeline rule; deletion confirmation) | `tools/TOOL_DESCRIPTIONS.md` | 1, 3 | AC-001, AC-003 | N/A | Explicit in issue |
| REQ-002 | Issue Implementation Intent and Required Changes (keep with corrected description; tests if kept and changed) | `tools/TOOL_DESCRIPTIONS.md` | 1, 3 | AC-001, AC-003 | N/A | Explicit in issue |
| REQ-003 | Issue Implementation Intent and Required Changes (identify the plan of set_cycle_rows) | `tools/TOOL_DESCRIPTIONS.md` | 1, 3 | AC-001, AC-003 | N/A | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria (recorded decision per tool in Plan and description file) | `tools/TOOL_DESCRIPTIONS.md` | 1, 3 | AC-001, AC-003 | N/A | Explicit in issue |
| REQ-002 | Issue Implementation Intent and Required Changes (keep with corrected description; tests if kept and changed) | `tests/tools/test_remove_list_lines.py` | 2 | AC-002 | `tests/tools/test_remove_list_lines.py` | Explicit in issue |
| REQ-005 | Issue AI Implementation Instruction (re-run the comparison on two further procedures) | N/A: verification only, no file row | 3 | AC-004 | Background comparison-run record check before the cycle report | Explicit in issue |
| REQ-006 | Issue Constraints (do not wire any tool into a skill or gate) | N/A: verification only, no file row | 3 | AC-005 | Diff inspection: no skill/rule/hook mapping changed | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-115257 -->
