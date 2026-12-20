## Goal
- End the `issue-to-plan` Step 5 validation quality baseline (radon, vulture, bandit) that every Python-target Plan pays without any Plan field recording it or any later pipeline phase reading it; keep the diff-cover number recording and the threshold requirement, which a later phase enforces.

## Priority
Medium

## Scope
- **In-Scope**: the owner decision record (Decision D1 below); removal of the `radon`/`vulture`/`bandit` command block, the `<scope>` paragraph, and the `rules/ai-execution.md` Repository Tool Usage #8 restatement from the Step 5 baseline subsection; the re-scope of the subsection's run condition, of the Step 5 Path A bullet's baseline mention (lines 302-305), and of the `workflow.md` Toolchain paragraph so only the diff-cover recording stays in Step 5 and the residual scan finds the trio only in the Toolchain paragraph; the matching `quickref.md` card entry and `SKILL.md` Path A and Tool Availability Guard wording; the re-recorded size-ceiling row in `tools/check_skill_size_baseline.txt` for the shrunk `workflow.md`; the residual-reference scan and the gate run.
- **Out-of-Scope**: `templates/plan.md` (only the kept branch would edit it; the removal branch was decided) and `tools/check_workitem_structure.py` with its tests (no new Plan field); `skills/issue-to-plan/workflow-path-b.md` and `skills/python-refactoring/` (Issue Constraint); the diff-cover threshold value; radon, vulture, or bandit configuration; Path B's analysis commands; any other Step 5 command.
- **Dependencies**: N/A: none. No open Issue or Plan covers the baseline (`rg -l "radon" plans/` open-plan scan found none; the Issue's own claim re-verified 2026-12-20).
  - **Depends on**: N/A: none

## Background
- `skills/issue-to-plan/workflow.md` lines 311-330 hold "#### Validation quality analysis (baseline — run regardless of Path A/B)": the run condition, the `radon cc` / `vulture` / `bandit` command block, the `<scope>` paragraph, the Repository Tool Usage #8 restatement, and the diff-cover sentences (lines 328-330); lines 302-305 (Path A bullet) and lines 34-35 (Toolchain paragraph) carry the baseline claim; lines 90-92 load `rules/toolchain.md` at Step 5 "where the diff-cover baseline is recorded". (Explicit in code, re-verified 2026-12-20 at `bc8a76223` after the wfopt008 trims shifted the lines by 2; original check at `8d4e49e40`)
- `skills/issue-to-plan/quickref.md` line 12 (step 5) and `skills/issue-to-plan/SKILL.md` Path A "Execution Path" ("establish the validation quality baseline in Step 5") repeat the baseline; the SKILL.md Tool Availability Guard names `radon` as an example. (Explicit in code)
- `templates/plan.md` has no field for the validation quality baseline; its only "baseline" text concerns checker size-ceiling files (lines 157-161). (Explicit in code)
- No pipeline phase after `issue-to-plan` reads the baseline: `skills/plan-to-implementation-procedure/` and `skills/code-implementation/` contain no `radon` or `vulture` mention, and `skills/code-implementation/workflow.md` names `bandit` only as the Step 3e security gate (lines 34, 377). No tool or test reads a baseline from a Plan file: the only `tools/` files naming `radon`/`vulture` are `tools/run_refactor_validation.py` (the refactoring gate) and `tools/TOOL_DESCRIPTIONS.md`. (Verified by grep and tools scan, re-verified 2026-12-20)
- The tools' enforcement lives downstream instead: `bandit` is `rules/toolchain.md` section 5, `diff-cover` is section 7 (enforced by `tools/run_validation_gates.py --full` and CI), and radon and vulture sit in `rules/toolchain.md`'s "Static analysis extras" line (line 227, details in `rules/toolchain-extras.md`). (Explicit in code, line re-verified 2026-12-20)
- The step entered the skill with `a7983a2e9` (2026-08-24, "merge issue-to-require and require-to-plan workflows into issue-to-plan"), carried over from the predecessor skill (`git log -S 'Validation quality analysis'`). (Verified by git log)
- Recent Plans that did run the baseline record it only ad hoc in `Design` prose (`plans/done/20261219-160356_capthr001_apply-capacity-thresholds-activation.md`, `plans/done/20261219-162036_embedw001_benchmark-embedding-worker-count.md`); no named field or reader consumes those records. (Operationally observed; the embedw001 path is `plans/done/` after that Plan's procedures were generated 2026-12-20)
- `skills/issue-to-plan/workflow.md` is 39907 B with the `tools/check_skill_size_baseline.txt` row 41 ceiling at exactly 39907 B (headroom 0 B); `quickref.md` (3123 B) and `SKILL.md` (6654 B) sit under the 20480 B limit with no baseline row. (`wc -c` and `check_skill_size.py` semantics, re-verified 2026-12-20: row 41 was re-recorded 39956 -> 39949 -> 39907 by the wfopt008 trim commits `c1b01fb18` and `d4df6cd73` after this Plan's evidence revision)

## Problem
Each Plan with a Python target runs three tools whose output has no defined destination or consumer, so an executor invents a destination or skips the run; the step is paid on every such Plan and its purpose is not written down anywhere.

## Reason for Change
The Issue's claims were re-verified against the current source on 2026-12-20 and all hold. The owner directive for this cycle (memo1 instruction, 2026-12-20) is to consider owner-confirmation items in detail and proceed with the recommended option; this Plan records that decision (Decision D1: remove) so the procedure can proceed. The pending ambiguity otherwise repeats on every future Python-target Plan.

## Implementation Intent
Take the removal branch of the Issue's two-branch intent: delete the three baseline commands and their `<scope>` and restatement paragraphs from Step 5, re-scope the Step 5 subsection and the Toolchain paragraph so the remaining validation-quality content is the diff-cover number recording and its threshold requirement, and bring the `quickref.md` card and the `SKILL.md` Path A wording to the same state. Re-record the shrunk `workflow.md` size-ceiling row in the same change, per the Plan-template rule that a shrink must tighten its ceiling row.

## Requirements
- `REQ-001`: Remove from `skills/issue-to-plan/workflow.md` Step 5 the `radon cc` / `vulture` / `bandit` command block, the `<scope>` paragraph, and the Repository Tool Usage #8 restatement (the rule itself stays in `rules/ai-execution.md`), and re-scope the subsection's run condition to the diff-cover recording's own condition (a target row changes a `scripts/` Python file; `rules/toolchain.md` section 7 measures only `scripts/`); keep the "See `rules/toolchain.md` section 7" sentence and the "The Plan MUST include raising it to the threshold" requirement unchanged.
- `REQ-002`: Re-scope the Toolchain paragraph so Step 5's baseline is stated as the diff-cover recording only, while `radon`, `vulture`, and `bandit` remain named as pipeline quality tools run at the implementation gates (`rules/toolchain.md` sections 5 and 7, `rules/toolchain-extras.md`) — keeping `workflow-path-b.md`'s pointer to this paragraph accurate without editing that file.
- `REQ-003`: Rewrite the `quickref.md` step-5 card entry from the three-tool baseline to the diff-cover number recording under the same condition.
- `REQ-004`: Bring `skills/issue-to-plan/SKILL.md` to the same state: the Path A "Execution Path" baseline phrase scoped to the diff-cover recording, and the Tool Availability Guard example list reduced to the tools the skill still runs — the guard currently reads "applies to `pydeps`, `radon`, and any other tool", so the edit removes `radon` from it (`pydeps` is already named), since no Step of the skill runs `radon` after REQ-001.
- `REQ-005`: Re-record the `tools/check_skill_size_baseline.txt` row for `skills/issue-to-plan/workflow.md` at the post-edit size with the file's dated comment form, closing the shrink advisory.
- `REQ-006`: Residual-reference and gate validation: `skills/issue-to-plan/` keeps no Step 5 command reference to `radon`, `vulture`, or `bandit` outside the re-scoped Toolchain paragraph and the untouched `workflow-path-b.md` header, and the gate set (`check_skills_references.py`, `check_skill_size.py`, `check_workitem_structure.py`, `run_validation_gates.py`) reports no failure.

## Implementation Target Files
**Freeze status**: Frozen

Amended 2026-12-20 (Step 3a correction): Background and row 1-4 evidence refreshed after the freshness check listed `skills/issue-to-plan/workflow.md`, `quickref.md`, `SKILL.md`, `tools/check_skill_size_baseline.txt`, `skills/code-implementation/workflow.md`, and `rules/toolchain.md` as changed since the evidence revision `8d4e49e40` (the wfopt008 trim commits): baseline subsection now lines 311-330, Toolchain claim lines 34-35, Path A bullet 302-305, `rules/toolchain.md` load line 90-92, `bandit` lines 34/377 in `skills/code-implementation/workflow.md`, "Static analysis extras" line 227; sizes are `workflow.md` 39907 B (row 41 already re-recorded 39956 -> 39949 -> 39907), `quickref.md` 3123 B, `SKILL.md` 6654 B. No claim was invalidated: the baseline block, the card line, the guard example, and the zero-headroom condition all still hold at the new positions. REQ-004 and Decision D4 re-worded: the guard already lists `pydeps`, so the edit removes `radon` from the example list. Row 1 responsibility and Scope gained the Step 5 Path A bullet re-scope: lines 302-305 carry a trio mention the residual scan in the Validation plan forbids outside the Toolchain paragraph (found while writing the row 1 procedure). `Evidence revision` re-recorded at `bc8a76223`.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify: remove the baseline command block, `<scope>` paragraph, and #8 restatement; re-scope the Step 5 subsection condition, the Path A bullet's baseline mention, and the Toolchain paragraph; keep the diff-cover sentences | Lines 311-330 hold the baseline subsection, lines 302-305 the Path A baseline mention, and lines 34-35 the Toolchain baseline claim; no Plan field or later phase consumes the trio (checked in Step 2, lines re-verified 2026-12-20) | REQ-001, REQ-002, REQ-006; AC-1, AC-3 | the lines above hold the wording; `wc -c` reports 39907 B, baseline row 41 ceiling 39907 B, headroom 0 B (re-checked 2026-12-20) | no test names this wording; gates `tools/check_skills_references.py`, `tools/check_skill_size.py` | Verified |
| `skills/issue-to-plan/quickref.md` | Modify: the step-5 card entry | Line 12 repeats the three-tool baseline the Issue removes | REQ-003; AC-2 | line 12 holds "Baseline `radon cc`, `vulture`, `bandit`"; 3123 B, limit 20480 B, no baseline row (re-checked 2026-12-20) | no test names this card line; gates as above | Verified |
| `skills/issue-to-plan/SKILL.md` | Modify: Path A Execution Path baseline phrase; Tool Availability Guard example tool | The Path A Execution Path sentence and the guard's `radon` example describe a run REQ-001 removes | REQ-004; AC-2 | the Execution Path sentence and guard block are in the Routing section; 6654 B, limit 20480 B, no baseline row (re-checked 2026-12-20) | no test names this wording; gates as above | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: row 41 and its comment line | The workflow edit shrinks a baselined file; a shrink must tighten its ceiling row in the same change (`templates/plan.md` checker-baseline rule) | REQ-005; AC-3 | row 41 is `skills/issue-to-plan/workflow.md 39907` (re-recorded from 39956 by the wfopt008 commits after the evidence revision); the comment form is `# Re-recorded at {size} ({date}, {plan id}): {cause}. The ceiling equals the accepted size.` (re-checked 2026-12-20) | `tests/tools/test_check_skill_size.py` (its live `repo_scan` check reads this file) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/issue-to-plan/workflow-path-b.md` | Its lines 23-24 point to the workflow.md Toolchain paragraph as the shared-tools list; the re-scope must keep that pointer accurate, and the file itself is out-of-scope (Issue Constraint) | REQ-002, Constraints |
| `skills/issue-to-plan/workflow-edge.md` | Step 5 loads it for the consumer-scan and design-decision sections; confirm it holds no baseline-trio wording (`rg` shows none) | REQ-006 |
| `rules/toolchain.md` | Sections 5 and 7 and the "Static analysis extras" line are the downstream enforcement the re-scoped paragraph must name correctly | REQ-001, REQ-002 |
| `rules/ai-execution.md` | Repository Tool Usage #8 — the rule the removed restatement paraphrases; stays unchanged | REQ-001 |
| `templates/plan.md` | The checker-baseline row rule (lines 157-161) the baseline-file row follows; the file stays unchanged (removal branch) | REQ-005 |

## Acceptance Criteria
- AC-1: `skills/issue-to-plan/workflow.md` Step 5 contains no `radon`, `vulture`, or `bandit` baseline command, and the diff-cover recording sentence and threshold-raise requirement are intact (`REQ-001`).
- AC-2: The card, `SKILL.md`, `workflow.md`, and its Toolchain paragraph state the same scope for Step 5, and `templates/plan.md` is unchanged (`REQ-002`, `REQ-003`, `REQ-004`).
- AC-3: `uv run python tools/check_skills_references.py`, `tools/check_skill_size.py`, `tools/check_workitem_structure.py`, and `tools/run_validation_gates.py` report no failure, and `tests/tools/test_check_skill_size.py` passes with the re-recorded row (`REQ-005`, `REQ-006`).

## Tests
- No new tests: the change is instruction text only (Issue Testing Expectations, removal branch).
- `uv run pytest tests/tools/test_check_skill_size.py` — its live `repo_scan` check validates the re-recorded ceiling row against the edited file (`REQ-005`, AC-3).
- Gate commands per the Validation plan (`REQ-006`, AC-3).

## Documentation Impact
N/A: no `docs/*.md` file changes. The documentation effect the Issue names is the instruction files of `skills/issue-to-plan/` themselves (`REQ-001`-`REQ-004`), which are pipeline instruction files outside `docs/`.

## Assumptions
- The owner directive in this cycle (memo1, 2026-12-20: consider owner-confirmation items in detail and proceed with the recommended option) authorizes recording and executing the removal decision; the owner can reverse it by a later directive at Plan review (Decision D1, UNK-01).
- The term "validation quality" stays usable for the remaining diff-cover recording, so the Step 5 subsection keeps one quality-analysis block rather than being deleted whole (`REQ-001`).
- Re-scoping the Toolchain paragraph (naming the trio as gate-run pipeline tools) is the smallest edit that keeps `workflow-path-b.md`'s pointer accurate while its file stays out-of-scope (`REQ-002`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers the kept branch (a named Plan field plus a named reader) over the removal branch | Only the owner can prefer kept; no repository evidence supports a reader | Adopted: the removal branch per the 2026-12-20 owner directive (Decision D1); a kept-branch reversal at Plan review re-opens `templates/plan.md` and `tools/check_workitem_structure.py`, both currently out-of-scope | False |
| UNK-02 | Whether `tools/check_skills_references.py` or the heading-cycle check flags the untouched `workflow-path-b.md` shared-tools header after the paragraph re-scope | The gate verdict on the edited wording | Run the gates at Phase 2; if a gate flags it, file a follow-up Issue instead of editing the out-of-scope file | False |
| UNK-03 | The exact post-edit byte size of `workflow.md`, hence the new ceiling value | The size after the edits land | Measure with `wc -c` / `tools/check_skill_size.py --headroom` at Phase 2 and re-record row 41 with `--update-baseline` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify | Medium: every issue-to-plan cycle reads Step 5 and the Toolchain paragraph | 26 | High (99% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/quickref.md` | Modify | Medium: every issue-to-plan cycle reads the card | 1 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/SKILL.md` | Modify | Medium: every issue-to-plan cycle reads Path A wording | 7 | High (96% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: the skill-size gate reads these rows | 20 | High (100% single author) | not applicable (not rsynced) |

## Design
Path classification: Path B (four modified files, more than 3; provisional Path A at Step 3 reclassified at Step 5 when the checker-baseline row joined the target set). Release unit: one unit — the three instruction files and the ceiling row land together because the card/`SKILL.md`/`workflow.md` agreement is an acceptance criterion and the ceiling row must close the shrink advisory in the same change; Phases 1-2 implement that unit.

- Decision D1 (the Issue's owner question, recorded per the 2026-12-20 owner directive to proceed with the recommended option): REMOVE the baseline trio from Step 5. Evidence: no Plan field exists (`templates/plan.md` grep), no later pipeline phase reads it (`skills/plan-to-implementation-procedure/` and `skills/code-implementation/` grep; `bandit` appears only as the Step 3e gate), no tool or test consumes it (tools scan), and `bandit` and `diff-cover` are enforced downstream by `rules/toolchain.md` sections 5 and 7 while `radon` and `vulture` live in the extras file and the refactoring gate (`tools/run_refactor_validation.py`), where a before/after comparison is the only setting that consumes such numbers. The kept branch's own premise — a named field plus a named reader — has no candidate consumer to name: every later phase already runs the tools it needs. The alternative (keep and formalize a field) was considered and rejected: it adds a template field, a checker change, and tests for a value no step reads.
- Decision D2 (Toolchain paragraph re-scope, not deletion): `workflow-path-b.md` lines 23-24 name the trio as shared tools "see `workflow.md`" and the Issue forbids editing that file; deleting the names from `workflow.md` would leave that pointer dangling. The re-scope keeps the names, re-attributing them to the implementation gates and extras, and edits only `workflow.md`.
- Decision D3 (kept subsection): the Step 5 subsection survives with the diff-cover recording as its only command sequence, its run condition aligned to `scripts/`-measured changes per `rules/toolchain.md` section 7; the Repository Tool Usage #8 restatement is deleted with the trio because the rule itself lives in `rules/ai-execution.md` and the sentence only qualified the deleted scans.
- Decision D4 (SKILL.md guard example): the guard's example list names `pydeps`, `radon`, and any other tool; after the removal the skill runs no `radon` Step, so the edit drops `radon` from the list — `pydeps` (used by the consumer scan the skill still loads via `workflow-edge.md`) is already named there.
- Architecture analysis: `N/A: no Python target file`. Dependency graphing: the change list is the four rows; readers of the edited text are `issue-to-plan` cycles (Steps 0/5), `tools/check_skill_size.py`, and `tools/check_skills_references.py`. Historical analysis: `tools/fill_affected_areas.py` churn in the `Affected areas` table; the step entered via `a7983a2e9`. Operational dependency inspection: `N/A` (no running service or production config reads skill instruction files; deploy.sh does not rsync `skills/`). Consumer scan (`rg` over `skills/`, `rules/`, `tools/`, `tests/`): the only cross-refs to "validation quality" are inside the three target files; no test pins the Step 5 wording (`tests/tools/` names of the skill are docstring-only); the only live test coupling is `tests/tools/test_check_skill_size.py`'s `repo_scan` check of the ceiling row. Predictable fallout (checked in Step 3): skill size — `workflow.md` has 0 B headroom above its ceiling and shrinks, so the ceiling row is a target; quickref and SKILL.md shrink without ceilings; tool inventory: no tool added or removed; pinned counts: none; generated blocks: none.

## Implementation steps
1. **Phase 1: Edit the three instruction files (one release unit)**
   - [ ] Apply `REQ-001` and `REQ-002` in `skills/issue-to-plan/workflow.md` (remove the baseline command block, `<scope>` paragraph, and #8 restatement; re-scope the Step 5 subsection condition and the Toolchain paragraph; keep both diff-cover sentences).
   - [ ] Apply `REQ-003` in `skills/issue-to-plan/quickref.md` (step-5 card entry).
   - [ ] Apply `REQ-004` in `skills/issue-to-plan/SKILL.md` (Path A Execution Path phrase and Tool Availability Guard example).
2. **Phase 2: Re-record the ceiling row and run the validation set**
   - [ ] Measure the post-edit sizes and apply `REQ-005` in `tools/check_skill_size_baseline.txt` (re-record row 41 with the file's dated comment form).
   - [ ] Run `REQ-006`: residual `rg` scan over `skills/issue-to-plan/`; `uv run python tools/check_skills_references.py`; `uv run python tools/check_skill_size.py`; `uv run pytest tests/tools/test_check_skill_size.py`; `uv run python tools/run_validation_gates.py` (the changed-document gate set includes `check_workitem_structure.py --file` for this Plan).

### Release units
**Unit**: baseline-removal | **Phases**: 1, 2 | **Reason**: the card, `SKILL.md`, and `workflow.md` must state the same Step 5 scope in the same change (AC-2), and `tools/check_skill_size.py` flags the shrink until the ceiling row is re-recorded (AC-3); landing any subset leaves an agreement or gate failure.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Instruction-text check | `rg -n "radon\|vulture\|bandit" skills/issue-to-plan/workflow.md` | Only the re-scoped Toolchain paragraph names them; no command block |
| `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/quickref.md`, `skills/issue-to-plan/SKILL.md` | Cross-reference and heading gates | `uv run python tools/check_skills_references.py` | No finding; if it flags the out-of-scope `workflow-path-b.md` header, file a follow-up Issue (UNK-02) |
| `skills/issue-to-plan/workflow.md` + `tools/check_skill_size_baseline.txt` | Size gate | `uv run python tools/check_skill_size.py`, then `uv run pytest tests/tools/test_check_skill_size.py` | Tightened row 41 passes with no shrink advisory or stale-entry failure; live `repo_scan` test passes |
| This Plan and all changed files | Structure and full gate set | `uv run python tools/finalize_plan.py` (Step 8a wrap), then `uv run python tools/run_validation_gates.py` | `check_workitem_structure.py` reports no finding on the Plan; no gate failure |

## Risks
- **Risk**: removing the baseline loses a per-Plan pre-change quality snapshot some recent Plans recorded ad hoc in Design prose → **Mitigation**: `bandit` and `diff-cover` remain enforced at the implementation gates, `radon` and `vulture` remain available through the extras file and the refactoring gate, and the removal is recorded here with its date and evidence so a future Plan can reverse it (Decision D1).
- **Risk**: the three instruction files drift apart when edited separately → **Mitigation**: one release unit landing all four rows together; AC-2's agreement is checked by the cross-reference gate.
- **Risk**: the re-scoped Toolchain paragraph becomes a second source for the trio's downstream roles and drifts from `rules/toolchain.md` → **Mitigation**: the paragraph names the gate document and sections rather than restating commands; UNK-02's gate run checks the pointer's validity.
- **Risk**: an executor reads the guard wording change as removing the Tool Availability Guard itself → **Mitigation**: `REQ-004` changes only the example tool name; the guard sentence stays.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Edit the three instruction files (one release unit) | Completed | — | 20261220-153117 |  |
| 2 | Phase 2: Re-record the ceiling row and run the validation set | Completed | — | 20261220-153117 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-142602_01_skills_issue-to-plan_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-142602_02_skills_issue-to-plan_quickref.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-142602_03_skills_issue-to-plan_SKILL.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-142602_04_tools_check_skill_size_baseline.txt.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-180137_wfopt004_plan-baseline-purpose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-100426
- **Evidence revision**: bc8a762239439419ca6c23223b2be89f70a8d9d6
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/quickref.md`, `skills/issue-to-plan/SKILL.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-142602 -->
