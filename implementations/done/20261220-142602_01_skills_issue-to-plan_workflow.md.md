# Procedure: skills/issue-to-plan/workflow.md

## Goal

Remove the `radon`/`vulture`/`bandit` Step 5 baseline from `skills/issue-to-plan/workflow.md` and re-scope the Step 5 subsection, the Path A bullet, and the Toolchain paragraph so the Step 5 baseline is the diff-cover number recording only (Plan REQ-001, REQ-002).

## Scope
**Release unit**: baseline-removal
- In scope: four text edits in `skills/issue-to-plan/workflow.md` (Toolchain paragraph, Step 5 Path A bullet, subsection run condition, and the deletions inside the subsection).
- Out of this document: the `quickref.md` card (Plan row 2), the `SKILL.md` wording (Plan row 3), the ceiling row re-record (Plan row 4), and `skills/issue-to-plan/workflow-path-b.md` (Plan Out-of-Scope; Decision D2 keeps its pointer valid through the Toolchain re-scope).

## Assumptions

- The subsection heading `#### Validation quality analysis (baseline — run regardless of Path A/B)` stays: `workflow-path-b.md` lines 5 and 25 name "the Validation quality analysis baseline (`workflow.md` Step 5)" and that file is out-of-scope; renaming the heading would strand those pointers (`Verified by grep`, 2026-12-20). The Plan's Assumption (the term stays usable for the diff-cover recording) is what keeps the heading meaningful after the trio is gone.
- The Path A bullet mention (lines 302-305) must be re-scoped too: the Plan's Validation plan expects `rg -n "radon|vulture|bandit" skills/issue-to-plan/workflow.md` to name the trio only in the re-scoped Toolchain paragraph, and that bullet names it today (Explicit in code, re-verified 2026-12-20; recorded in the Plan's Amended line).
- The `tools/`-only case drops out of the run condition because `rules/toolchain.md` section 7 measures coverage only for `scripts/`: "Coverage is measured only for `scripts/`, and `diff-cover` reads only changed lines of it" (line 168, Explicit in code). REQ-001's condition wording follows from that.

## Design decisions

- Four targeted edits instead of a subsection rewrite: the diff-cover sentences in `skills/issue-to-plan/workflow.md` (lines 328-330) and the heading stay byte-identical, which keeps the section 7 reference and the threshold requirement untouched as REQ-001 requires.
- The re-scoped Toolchain parenthetical names the downstream owners (`rules/toolchain.md` sections 5 and 7, `rules/toolchain-extras.md`) rather than restating commands: Decision D2's no-second-source rule, and `workflow-path-b.md` lines 23-24 keep resolving to a paragraph that still names all four tools.

## Alternatives considered

- Delete the whole subsection and move the diff-cover sentences into Step 5's Plan-generation bullet: rejected — it strands the `workflow-path-b.md` heading references (Assumptions) and enlarges the diff beyond REQ-001's "keep the subsection".
- Delete the trio names from the Toolchain paragraph: rejected — `workflow-path-b.md` is out-of-scope and its "see `workflow.md`" pointer would dangle (Decision D2).

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
1. In the `## Toolchain` paragraph, replace the parenthetical

   ```text
   (validation quality baseline, Step 5; the commands in Step 5 are the whole baseline, `semgrep` and `pytest-testmon` are not part of it)
   ```

   with

   ```text
   (pipeline quality tools: Step 5 records the `diff-cover` baseline number only; `radon`, `vulture`, and `bandit` run at the implementation gates — `rules/toolchain.md` sections 5 and 7 and `rules/toolchain-extras.md`; `semgrep` and `pytest-testmon` are not part of the baseline)
   ```

   Keep the four tool names, the "`rg`/`fd`/`ast-grep`" lead-in, and the `tools/finalize_plan.py` sentence unchanged.
2. In Step 5's Path A bullet, replace

   ```text
   Still establish the validation quality baseline (radon/vulture/bandit/diff-cover, lightweight or full as installed) — this baseline is not skipped (see `SKILL.md` Path A).
   ```

   with

   ```text
   Still record the validation quality baseline in Step 5 (the `diff-cover` number) — this baseline is not skipped (see `SKILL.md` Path A).
   ```
3. In `#### Validation quality analysis (baseline — run regardless of Path A/B)`, replace the run-condition paragraph

   ```text
   Run it whenever at least one `Implementation Target Files` row is a Python file under
   `scripts/` or `tools/`. When none is (a docs-, skills-, or templates-only change), record
   the baseline as `N/A: no Python target` and run none of the commands below.
   ```

   with

   ```text
   Record it whenever at least one `Implementation Target Files` row changes a Python file under
   `scripts/`. When none is (a `tools/`-, docs-, skills-, or templates-only change), record the
   baseline as `N/A: no scripts/ Python target`: `rules/toolchain.md` section 7 measures coverage
   only for `scripts/`.
   ```
4. Delete the subsection's bash code block (the fence line plus the `radon cc`, `vulture`, and `bandit` lines), the `<scope>` paragraph that follows it (both lines), and the Repository Tool Usage #8 restatement line (the one beginning "Per `rules/ai-execution.md` Repository Tool Usage #8"), together with the blank lines they leave doubled. Leave the subsection heading and the three diff-cover sentences byte-identical.

### Method
Four text edits in one instruction file; no tool or test logic changes.

### Details
- Line anchors in `skills/issue-to-plan/workflow.md` at procedure-writing time (2026-12-20): Toolchain claim at lines 34-35, Path A bullet at lines 302-305, subsection at lines 311-330 (command block at lines 317-321, `<scope>` paragraph at lines 323-324, #8 restatement at line 326, diff-cover sentences at lines 328-330). Apply the edits from the quoted strings, not the numbers: deletions shift every later line.
- `skills/issue-to-plan/workflow.md` is at its ceiling (39907 B against row 41's 39907 B): every edit here only removes or shortens text, so the file ends under its ceiling and `tools/check_skill_size.py` reports the shrink advisory until Plan row 4 re-records the row — the two rows are one release unit for that reason.
- Step 0's load line (90-92, "`rules/toolchain.md` at Step 5 where the diff-cover baseline is recorded") is already accurate for the re-scoped baseline and gets no edit.

## Compatibility considerations

- `skills/issue-to-plan/quickref.md` (row 2), `skills/issue-to-plan/SKILL.md` (row 3), and the ceiling row (row 4) must land in the same commit: AC-2's wording agreement and AC-3's size gate fail for any subset (Plan Release unit baseline-removal).
- `skills/issue-to-plan/workflow-path-b.md` is not edited: its lines 5, 23-25 keep resolving because the names and the heading survive (Decision D2). If `tools/check_skills_references.py` still flags it after the edit, the Plan's UNK-02 path applies: file a follow-up Issue, do not touch that file.
- No test pins this wording (`tools/check_plan_target_rows.py` row 1 report, 2026-12-20); the consumers are the gate commands below and future `issue-to-plan` cycles reading Step 5.

## Security considerations

N/A: instruction-text edit. `bandit` keeps running at the implementation gate (`rules/toolchain.md` section 5), so no security check is lost by this file's removal (Decision D1).

## Rollback considerations

- `git revert` of the release-unit commit restores all four files together; a partial revert of this file alone re-opens the AC-2 wording mismatch.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Residual-reference scan | `rg -n "radon\|vulture\|bandit" skills/issue-to-plan/workflow.md` | The trio appears only in the re-scoped Toolchain paragraph; no command block and no Path A bullet mention (AC-1, REQ-006) |
| `skills/issue-to-plan/workflow.md` | Diff-cover sentences intact | `rg -n "section 7" skills/issue-to-plan/workflow.md` | The two kept sentences still present (REQ-001). Note: the plan-issued pattern `rules/toolchain.md section 7` never matches this file because every citation carries a backtick between the path and `section 7` (verified 20261220-152706) |
| `skills/issue-to-plan/workflow.md` | Cross-reference gate | `uv run python tools/check_skills_references.py` | No finding; a `workflow-path-b.md` finding takes the UNK-02 follow-up-Issue path |
| `skills/issue-to-plan/workflow.md` | Size gate | `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` | Size below 39907 B; the shrink advisory closes only after Plan row 4's re-record lands |

## Completion criteria

- The Step 5 subsection holds no `radon`, `vulture`, or `bandit` command and names the diff-cover recording as its only baseline; the Toolchain paragraph still names all four tools with their gate owners; the scan and gate commands above pass (AC-1, AC-3).

## Out of Scope

- `skills/issue-to-plan/quickref.md`, `skills/issue-to-plan/SKILL.md`, `tools/check_skill_size_baseline.txt` (rows 2-4), `skills/issue-to-plan/workflow-path-b.md`, `rules/toolchain.md`, and the diff-cover threshold value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-153016 | 20261220-153016 | Four edits applied; trio survives only in the re-scoped Toolchain paragraph. Lands in the same commit as rows 2-4 (see Compatibility) |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test names this wording (Plan row 1 Related Tests); gates only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-153016 | 20261220-153016 | Residual scan: trio only at lines 34-35; section-7 sentences present (3); `check_skills_references.py` no finding; `check_skill_size.py --headroom`: 39583 B, headroom 324 B |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is itself an instruction file; no `docs/` file is in scope (Plan Documentation Impact) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-006`
- **Source issue**: issues/20261219-180137_wfopt004_plan-baseline-purpose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-100426_wfopt004_plan-baseline-purpose.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-142602
- **Related target files**: `skills/issue-to-plan/workflow.md`
