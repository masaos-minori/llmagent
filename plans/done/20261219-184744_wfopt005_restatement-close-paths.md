## Goal
- Keep one canonical statement of the evidence-freshness exit-code handling and of the issue-archive move prohibition, point the workflows at it, and state one default close path in `code-implementation` Step 7, without removing any gate a step needs on its own.

## Priority
Low

## Scope
- **In-Scope**: the exit-code handling of `tools/check_evidence_freshness.py` (move to `rules/ai-execution.md` Adversarial Verification (Base); reference from `skills/plan-to-implementation-procedure/workflow.md` Step 3a and `skills/code-implementation/workflow.md` Step 3a); the archive-move prohibition restated in `skills/issue-to-plan/workflow.md` Step 10; the close-path sentence of `skills/code-implementation/workflow.md` Step 7; the three workflow ceiling rows of `tools/check_skill_size_baseline.txt`
- **Out-of-Scope**: the archive-move prohibition in `skills/code-implementation/workflow.md` Step 7 (kept: the workflow states that `rules/workflow-lifecycle.md` Archival Move does not apply to it, so the line is its own rule, not a restatement); a card-versus-workflow drift checker (a tool change needs its own Issue if the owner wants it); the pointer and Step 0 changes of the Plans `wfopt001` and `wfopt002`; any tool behavior; `skills/code-implementation/workflow-edge.md` Batch mode text
- **Dependencies**: sequencing only: the Plans `wfopt003`, `wfopt001`, and `wfopt002` edit other lines of the same workflow files and re-record the same ceiling rows; this Plan edits last, so its row values are measured after theirs
  - **Depends on**: plans/20261219-183938_wfopt003_ambiguous-instructions.md | phase all | same workflow files and ceiling rows
  - **Depends on**: plans/20261219-184425_wfopt001_pointer-lookups.md | phase all | same workflow files and ceiling rows
  - **Depends on**: plans/20261219-184618_wfopt002_step0-load-scope.md | phase all | same code-implementation workflow file and ceiling row

## Background
`rules/ai-execution.md` Adversarial Verification (Base) (lines 78-99) states the unchanged-claims part of the freshness check ("A claim whose files `uv run python tools/check_evidence_freshness.py check <document>` reports unchanged ... is cited as verified at that revision without re-reading") and says "A workflow that applies this section states so with a short reference — it does not restate this procedure inline." `skills/plan-to-implementation-procedure/workflow.md` Step 3a (line 190) and `skills/code-implementation/workflow.md` Step 3a (line 293) each restate the full handling: exit 0 means nothing changed and MUST NOT re-verify; exit 1 is a re-verify signal for the files on the `changed:`, `uncommitted:`, and `unrecorded:` lines; exit 2 or a tool failure means verify all claims. Both are about 330 B.

The archive move prohibition ("`git mv` only; no `mv`, `cp` plus `rm`, or file-copy API; report `Blocked` on failure") is the rule of `rules/workflow-lifecycle.md` Archival Move (lines 169-194). `skills/issue-to-plan/workflow.md` Step 10 applies that section by reference (line 603) and then restates the prohibition at lines 628-630. `skills/code-implementation/workflow.md` Step 7 (line 523) restates it too, but lines 485-486 of the same workflow say that `rules/workflow-lifecycle.md` "applies here only through Target Validation (Step 1), Plan Amendment Approval Classes and the Correction-and-Recheck Cycle Bound (Step 3b); its Archival Move and Plan Freeze rules do not apply", so that line is the workflow's own rule and stays.

`skills/code-implementation/workflow.md` Step 7 (lines 507-521) says "Prefer `close-implementation`" and then offers to "close each cycle with `close-implementation` ... or close and update the Plan in one verified call with `tools/close_procedures_batch.py`"; `workflow-edge.md` Batch mode adds `tools/build_batch_close_records.py` with `tools/set_step_status_batch.py`. Step 7 already names `close-implementation` as the preferred path; the open point is which path a batch run takes first.

Step 2 corrected the Issue on two points. The `code-implementation` Step 7 prohibition is not a redundant restatement (above), so the archive-move consolidation applies to `issue-to-plan` only. And a lexical scan on 2026-12-19 found no verbatim duplication of normative sentences in these files, so the remaining overlap is paraphrase and is small, as the Issue says. `tools/check_skills_references.py` checks that a tool path named in a card exists (`card-unknown-tool`); no tool compares a card's commands with the workflow's.

## Problem
A change to the exit-code handling must be made in two workflows (and the rule file would drift), and a reader of `code-implementation` Step 7 must choose among `close-implementation`, `close_procedures_batch.py`, and a direct `git mv`. The cost is small per cycle and grows with each edit.

## Reason for Change
Nothing fails today and the saving is a few hundred bytes per workflow, so this is Low. It removes a paraphrase that the shared rule itself says a workflow must not restate.

## Implementation Intent
Make `rules/ai-execution.md` Adversarial Verification the single statement of the exit-code handling, reduce the two workflow copies to a reference plus the local command, drop the `issue-to-plan` prohibition restatement in favor of the Archival Move reference it already has, and word `code-implementation` Step 7 so one path is the default and the other is a named exception. Keep every local gate: the `MUST NOT re-verify` effect remains in the shared rule, read by each workflow at Step 0.

## Requirements
- `REQ-001`: `rules/ai-execution.md` Adversarial Verification (Base) states the full exit-code handling of `check_evidence_freshness.py check`: exit 0 means do not re-verify; exit 1 is a re-verify signal, not a defect, and only the files on the `changed:`, `uncommitted:`, and `unrecorded:` lines are re-verified; exit 2 or a tool failure means verify all claims.
- `REQ-002`: `skills/plan-to-implementation-procedure/workflow.md` Step 3a and `skills/code-implementation/workflow.md` Step 3a keep the local command (`check {plan_path}` or `check {procedure_path}`) and the `--drift` citation step, and replace the restated exit-code handling with a reference to `rules/ai-execution.md` Adversarial Verification (Base).
- `REQ-003`: `skills/issue-to-plan/workflow.md` Step 10 states the direct fallback command with a reference to `rules/workflow-lifecycle.md` Archival Move for the prohibition, and keeps the rule that the direct command skips the `Frozen` check.
- `REQ-004`: `skills/code-implementation/workflow.md` Step 7 names `close-implementation` as the default close path for one procedure and states in one sentence that a batch run closes through the path of `workflow-edge.md` Batch mode; no path is removed.
- `REQ-005`: the three workflow rows of `tools/check_skill_size_baseline.txt` record the measured post-edit sizes with dated comment lines (a shrink tightens the row); no other row changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/ai-execution.md` | Modify: the freshness bullet of Adversarial Verification (Base) | It states only the unchanged part and tells workflows not to restate the procedure | `REQ-001`; AC-1 | lines 93-96 hold the bullet and lines 97-98 the no-restate rule; `wc -c` reports 16512 B against the 20480 B limit, no ceiling row (checked in Step 3) | no test names this bullet; gates `tools/check_skills_references.py`, `tools/check_skill_size.py` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: the freshness sentences of Step 3a | They restate the exit-code handling | `REQ-002`; AC-2 | line 190 holds the sentences; `wc -c` reports 31054 B, ceiling 31054 B (checked in Step 3) | no test names this wording; gates as above plus `tools/check_skills_heading_cycles.py` | Verified |
| `skills/code-implementation/workflow.md` | Modify: the freshness sentences of Step 3a and the close-path bullets of Step 7 | Same restatement at line 293; Step 7 lines 507-521 offer three paths | `REQ-002`, `REQ-004`; AC-2, AC-4 | line 293 and lines 507-521 hold the text; `wc -c` reports 40719 B, ceiling 40719 B (checked in Step 3) | no test names this wording; gates as above | Verified |
| `skills/issue-to-plan/workflow.md` | Modify: the direct-command bullet of Step 10 | It restates the Archival Move prohibition that line 603 already applies by reference | `REQ-003`; AC-3 | lines 628-630 hold the bullet; `wc -c` reports 39741 B, ceiling 39741 B (checked in Step 3) | no test names this wording; gates as above | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: the three workflow rows and their comment lines | The edits move three file sizes | `REQ-005`; AC-5 | the rows read 40719, 39741, and 31054 for the three workflows (checked in Step 3) | no test names this file; gate `tools/check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/workflow-lifecycle.md` | Archival Move (lines 169-194) is the canonical prohibition; it must not change | `REQ-003` |
| `tools/check_evidence_freshness.py` | Defines the exit codes the rule states (0, 1, 2) | `REQ-001`, `REQ-002` |
| `skills/code-implementation/workflow-edge.md` | Batch mode names the batch close path that `REQ-004` refers to | `REQ-004` |
| `tools/manage_workitem_stage.py` | Defines `close-implementation` | `REQ-004` |
| `tools/close_procedures_batch.py` | The batch close tool named in Step 7 | `REQ-004` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the bullet in `rules/ai-execution.md` states the three exit-code outcomes, and each statement matches `tools/check_evidence_freshness.py` (verified by `--help` and the tool's docstring).
- AC-2 (`REQ-002`): `rg -n "re-verify only the files" skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` returns no line, each workflow still names its local `check` command, and the `--drift` citation step of `plan-to-implementation-procedure` is unchanged.
- AC-3 (`REQ-003`): `skills/issue-to-plan/workflow.md` Step 10 no longer lists `mv`, `cp` plus `rm`, and file-copy APIs, still names `git mv`, still refers to Archival Move, and still says the direct command skips the `Frozen` check.
- AC-4 (`REQ-004`): Step 7 states the default and the batch exception, and `close-implementation`, `close_procedures_batch.py`, and the direct `git mv` all remain named.
- AC-5 (`REQ-005`): the three rows equal the measured sizes, each carries a dated comment, and `git diff` of the file touches only those rows and comments.
- AC-6 (all): `uv run python tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/run_validation_gates.py` exit 0, and `git diff --name-only` lists exactly the five target rows.

## Tests
- No test is added or changed: instruction text only, as the Issue's Testing Expectations state.
- `uv run python tools/check_evidence_freshness.py --help` and a read of the tool (AC-1): confirm the exit codes before they move into the rule.
- `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py` (AC-5, AC-6).

## Documentation Impact
N/A: no `docs/*.md` states the exit-code handling or the move prohibition (`rg -ln "check_evidence_freshness|Archival Move" docs/` is run in the procedure). The change is limited to the files listed.

## Assumptions
- Overlap judgment (Step 8b): the overlaps with the Plans `wfopt003`, `wfopt001`, and `wfopt002` on the three workflows and the baseline file are sequencing dependencies, not conflicts: they edit other lines (Step 6, pointers, Step 0), and this Plan's lines (Step 3a, Step 7 close bullets, Step 10 bullet) are disjoint from theirs.
- The shared rule is read in full at Step 0 of each workflow (it stays whole under the Plan `wfopt002`), so moving the handling there does not remove it from any cycle's context.
- The Step 7 default path is `close-implementation` because Step 7 already says "Prefer" it; `UNK-01` records the owner's choice.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which close path the owner wants as primary for one procedure and for a batch | An owner preference; Step 7 already says "Prefer `close-implementation`" | Adopted: `close-implementation` for one procedure, the `workflow-edge.md` Batch mode path for a batch; a different choice changes one sentence of Step 7, not the file set | False |
| UNK-02 | Whether a card-versus-workflow drift check is wanted | An owner decision | Excluded from this Plan; a tool change needs its own Issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/ai-execution.md` | Modify | Medium: loaded in full by every pipeline cycle, one bullet changes | 3 | High (94% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: every plan-to-procedure cycle reads Step 3a | 24 | High (98% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: every implementation cycle reads Step 3a and Step 7 | 23 | High (99% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Medium: every issue-to-plan cycle reads Step 10 | 25 | High (99% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Medium: the skill-size gate reads these rows | 18 | High (100% single author) | not applicable (not rsynced) |

## Design
- Proposed bullet for `rules/ai-execution.md`: "A claim whose files `uv run python tools/check_evidence_freshness.py check <document>` reports unchanged since the document's `Evidence revision` is cited as verified at that revision without re-reading (exit 0). Exit 1 is a re-verify signal, not a defect: re-verify only the files on its `changed:`, `uncommitted:`, and `unrecorded:` lines. Exit 2 or a tool failure: verify all claims. A new, tree-wide-search, or otherwise unrecorded claim is verified in full." About +250 B.
- Workflow wording: "Apply its unchanged-since skip: run `uv run python tools/check_evidence_freshness.py check {plan_path}` (exit codes: `rules/ai-execution.md` Adversarial Verification (Base))." About -230 B per workflow.
- Step 10 wording: "Direct command (fallback): `git mv issues/{filename}.md issues/done/{filename}.md` (prohibitions: `rules/workflow-lifecycle.md` Archival Move)." About -60 B.
- Rejected alternative: also reference the Archival Move from `code-implementation` Step 7, rejected because the workflow states that rule does not apply to it.
- Architecture analysis: `N/A: no Python target file`. Dependency graphing: the change list is the five rows. Historical analysis: `tools/fill_affected_areas.py` output is in the table. Operational dependency inspection: `N/A`. Consumer scan: `not affected`. Predictable fallout (checked in Step 3): skill size, the three workflows shrink and need tightened rows, and `rules/ai-execution.md` grows 250 B against 3968 B of headroom; pinned counts, `tests/tools/test_run_validation_gates.py` names `check_evidence_freshness` as a gate, not the rule wording; tool inventory, none; generated blocks, none.

## Implementation steps
1. **Phase 1: The canonical rule**
   - [ ] Verify the exit codes against `tools/check_evidence_freshness.py`, then replace the freshness bullet of Adversarial Verification (Base) in `rules/ai-execution.md` with the full handling (`REQ-001`; `rules/ai-execution.md`)
2. **Phase 2: The two Step 3a references**
   - [ ] In `skills/plan-to-implementation-procedure/workflow.md` Step 3a, replace the restated handling with the reference, keeping the `check` command and the `--drift` step (`REQ-002`; `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] In `skills/code-implementation/workflow.md` Step 3a, do the same and reword the Step 7 close bullets to name the default and the batch exception (`REQ-002`, `REQ-004`; `skills/code-implementation/workflow.md`)
3. **Phase 3: The issue-archive restatement**
   - [ ] In `skills/issue-to-plan/workflow.md` Step 10, replace the prohibition list with the Archival Move reference (`REQ-003`; `skills/issue-to-plan/workflow.md`)
4. **Phase 4: Ceiling rows**
   - [ ] After the sibling Plans and Phases 1-3 are final, set the three workflow rows of `tools/check_skill_size_baseline.txt` to the measured sizes with dated comments; do not run `--update-baseline` (`REQ-005`; `tools/check_skill_size_baseline.txt`)
5. **Phase 5: Verification**
   - [ ] Run every Validation plan command and confirm the diff scope. No deploy step: no `scripts/` or `config/` file changes (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; `rules/ai-execution.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_evidence_freshness.py` | Fact check | `uv run python tools/check_evidence_freshness.py --help` and a read of its exit handling | the three outcomes match the new rule (AC-1) |
| the two workflows | Wording sweep | `rg -n "re-verify only the files" skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` | no line (AC-2) |
| `skills/issue-to-plan/workflow.md` | Wording sweep | `rg -n "file-copy APIs" skills/issue-to-plan/workflow.md` | no line, and Archival Move is still cited (AC-3) |
| the workflow and the baseline | Gate (skill size) | `uv run python tools/check_skill_size.py` | exit 0, rows equal measured sizes (AC-5) |
| all five target files | Gate (references, headings, whole diff) | `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/run_validation_gates.py` | exit 0 (AC-6) |
| all five target files | Diff scope | `git diff --name-only` | exactly the five rows (AC-6) |

- Validation baseline (checked in Step 5): `N/A: no Python target`.

## Risks
- **Risk**: a moved sentence loses a requirement or exception → **Mitigation**: each moved sentence is traceable in the canonical file (AC-1), and the procedure diffs old and new text word by word.
- **Risk**: a workflow's local gate becomes unreadable without the moved text → **Mitigation**: the local command and the `MUST NOT re-verify` effect stay referenced from the step, and the shared rule is loaded at Step 0 of every cycle; the procedure stops and reports if a gate cannot be read without it.
- **Risk**: the shared rule and the tool disagree on the exit codes → **Mitigation**: Phase 1 verifies the codes against the tool before the text moves.
- **Risk**: sibling Plans collide on the baseline rows → **Mitigation**: this Plan edits last and sets each row from measured sizes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the exit-code handling into `rules/ai-execution.md` | Completed | — | 20261219-191731 |  |
| 2 | Replace the two Step 3a restatements with references and word Step 7's default path | Completed | — | 20261219-191731 |  |
| 3 | Replace the `issue-to-plan` Step 10 prohibition restatement | Completed | — | 20261219-191731 |  |
| 4 | Re-record the three workflow ceiling rows | Completed | — | 20261219-191731 |  |
| 5 | Run the validation plan commands and confirm the diff scope | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-190427_01_rules_ai-execution.md.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261219-190427_02_skills_plan-to-implementation-procedure_workflow.md.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261219-190427_03_skills_code-implementation_workflow.md.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261219-190427_04_skills_issue-to-plan_workflow.md.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261219-190427_05_tools_check_skill_size_baseline.txt.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-180138_wfopt005_restatement-close-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-184744
- **Evidence revision**: 7b1d53eb1c0f1871156d20708600ff46d2afbfd0
- **Related target files**: `rules/ai-execution.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `rules/ai-execution.md` | 1, 5 | AC-1 | N/A |  |
| REQ-002 |  | `skills/plan-to-implementation-procedure/workflow.md` | 2, 5 | AC-2 | N/A |  |
| REQ-002 |  | `skills/code-implementation/workflow.md` | 2, 5 | AC-2, AC-4 | N/A |  |
| REQ-004 |  | `skills/code-implementation/workflow.md` | 2, 5 | AC-2, AC-4 | N/A |  |
| REQ-003 |  | `skills/issue-to-plan/workflow.md` | 3, 5 | AC-3 | N/A |  |
| REQ-005 |  | `tools/check_skill_size_baseline.txt` | 4, 5 | AC-5 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-190427 -->
