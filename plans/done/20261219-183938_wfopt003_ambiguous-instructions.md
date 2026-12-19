## Goal
- Remove three instructions from the pipeline workflows that can lead an agent to a wrong action: the stale no-op `--stage-only` in the batch-close text, the dependency check in `issue-to-plan` Step 6 that has no criterion, and the "where practical" link check in `code-implementation` Step 6.

## Priority
Medium

## Scope
- **In-Scope**: `skills/code-implementation/workflow-edge.md` lines 43, 85, and 189 (`--stage-only`); `skills/code-implementation/workflow.md` Step 6 line 467 ("where practical"); `skills/issue-to-plan/workflow.md` Step 6 lines 435-436 ("judge whether this Plan needs them done first"); the two size-ceiling rows of `tools/check_skill_size_baseline.txt` that the two workflow edits move
- **Out-of-Scope**: Step 3 of `skills/plan-to-implementation-procedure/workflow.md` (verified already ordered in prose, lines 178-180); any tool option; other uses of "judge" or "relevant" in the workflows; the pointer wording and Step 0 load lists (sibling issues on pointer lookups and load scope); the restatement consolidation (a sibling issue)
- **Dependencies**: sequencing only: the sibling issues `wfopt001` (pointer lookups), `wfopt002` (load scope), and `wfopt005` (restatement consolidation) edit other lines of the same workflow files and the same baseline file, so each later Plan re-reads the current sizes; the Plan `wfload001` this builds on is archived and landed (commit `23e9375d5`)
  - **Depends on**: N/A: none

## Background
`skills/code-implementation/workflow-edge.md` Batch mode (plan batch, line 43; release unit, line 85) tells the executor to run Step 7 "with `--stage-only`", and line 189 refers to "Step 7's `--stage-only`". `skills/code-implementation/workflow.md` Step 7 (line 514) says "Staging is the default (`--stage-only` is still accepted as a no-op)". The flag is defined on `close-implementation` through `tools/_workitem_stage_parser.py` (line 83 onward) and exercised in `tests/tools/test_manage_workitem_stage.py` (lines 365, 1222). `uv run python tools/close_procedures_batch.py --help` lists only `--plan`, `--plan-steps`, `--complete-rows`, `--note`, and `--dry-run`, and line 43 puts `tools/close_procedures_batch.py` in a parenthesis directly after the flag.

`skills/issue-to-plan/workflow.md` Step 6 (lines 432-440) checks every Issue `Dependencies` entry and says to "read those rows and judge whether this Plan needs them done first", then records `Blocking? = True` when the Plan "cannot be implemented before it". Neither phrase gives a criterion.

`skills/code-implementation/workflow.md` Step 6 (line 467) ends a manual-check list with "Edited relative links are valid where practical." `rules/tool-gates.md` (line 19) assigns the internal link reachability of `docs/*.md` to `tools/check_docs_structure.py`.

Step 2 corrected the Issue in two places. First, the Issue says the batch-close text pairs `--stage-only` with a command that rejects it. The flag belongs to Step 7's `close-implementation` call, where it is accepted, so the defect is a stale no-op flag plus a parenthesis that can be read as attaching it to `close_procedures_batch.py`. Second, the Issue's item on the lettered order of `plan-to-implementation-procedure` Step 3 is already resolved: lines 178-180 state "Step 3b runs once, before the row loop starts. Then, for each target-file row in order, apply 3a ..., 3c ..., and 3d ..., in that order." That item is dropped.

## Problem
An agent that reads the batch-close text literally can pass `--stage-only` to `close_procedures_batch.py` and get a usage error. Two agents can classify the same open dependency differently, so one Plan records `Blocking? = True` and another `False` for the same ordering. "Where practical" leaves open which links the executor must check.

## Reason for Change
Each fix removes a place where the written text and the tool, or the intended decision, disagree, at a cost of a few lines. It is Medium because it affects AI operation accuracy, not product behavior.

## Implementation Intent
Drop the stale flag from the batch-close text and say which call archives. Give the dependency check a decision rule an executor applies without judgment. Replace "where practical" with the named checker and the residual manual scope. Keep every stop condition and the meaning of `Blocking?`. Record the growth of the two baselined workflows by re-recording their ceiling rows, following the precedent in `tools/check_skill_size_baseline.txt` for a clarity change.

## Requirements
- `REQ-001`: `skills/code-implementation/workflow-edge.md` no longer instructs `--stage-only` at lines 43, 85, and 189, and its batch-close text states that Step 7 stages the archival rename by default and that `tools/close_procedures_batch.py` takes no staging flag.
- `REQ-002`: `skills/issue-to-plan/workflow.md` Step 6 states a criterion for an open dependency: it must be done first when an open Issue or Plan row changes a file listed in this Plan's `Implementation Target Files`, or a symbol or contract that a target row depends on; otherwise `Blocking? = False`. The `Blocking? = True` semantics and the `Needs confirmation` case for an unreadable dependency stay as written.
- `REQ-003`: `skills/code-implementation/workflow.md` Step 6 no longer says "where practical". It names `tools/check_docs_structure.py` for `docs/` links and states that the executor checks by hand only edited relative links outside `docs/`.
- `REQ-004`: `tools/check_skill_size_baseline.txt` rows for `skills/code-implementation/workflow.md` (row 22) and `skills/issue-to-plan/workflow.md` (row 31) record the measured post-edit sizes with dated comment lines; no other row changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Modify: the three `--stage-only` mentions of Batch mode | The flag is a no-op and sits beside a tool that rejects it | `REQ-001`; AC-1 | lines 43, 85, 189 contain `--stage-only`; `close_procedures_batch.py --help` lists no such option; `wc -c` reports 18101 B against the 20480 B limit (headroom 2379 B, no baseline row) (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py` covers the flag on `close-implementation` only; gates `tools/check_skills_references.py`, `tools/check_skill_size.py` | Verified |
| `skills/issue-to-plan/workflow.md` | Modify: the open-dependency sentence of Step 6 | "judge whether this Plan needs them done first" has no criterion | `REQ-002`; AC-2 | lines 435-437 hold the sentence; `wc -c` reports 39741 B and `check_skill_size.py --headroom` reports ceiling 39741 B, headroom 0 B (checked in Step 3) | no test names this Step 6 text; gates as above | Verified |
| `skills/code-implementation/workflow.md` | Modify: one bullet of Step 6 | "where practical" leaves the link check to the executor | `REQ-003`; AC-3 | line 467 holds the bullet; `rules/tool-gates.md` line 19 assigns `docs/` link reachability to `tools/check_docs_structure.py`; `wc -c` reports 40719 B, ceiling 40719 B, headroom 0 B (checked in Step 3) | no test names this bullet; gates as above | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: rows 22 and 31 and their comment lines | The two edits above grow their files past a 0 B headroom | `REQ-004`; AC-4 | row 22 is `skills/code-implementation/workflow.md 40719`, row 31 is `skills/issue-to-plan/workflow.md 39741`; the comment form is `# Re-recorded at {size} ({date}, {plan id}): {cause}. The ceiling equals the accepted size.` (checked in Step 3) | no test names this file; gate `tools/check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/code-implementation/workflow.md` | Step 7 (line 514) states that `--stage-only` is a no-op, which the edge text must match | `REQ-001` |
| `tools/_workitem_stage_parser.py` | Defines `--stage-only` and `--commit` for the `close-*` subcommands (line 83 onward) | `REQ-001` |
| `rules/tool-gates.md` | Line 19 names `check_docs_structure.py` for internal link reachability | `REQ-003` |
| `skills/plan-to-implementation-procedure/workflow.md` | Lines 178-180 show that Step 3's order is already stated; evidence for the dropped item | `REQ-001` |
| `templates/plan.md` | The Dependencies and Unknowns conventions the new Step 6 criterion feeds | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n -- "--stage-only" skills/code-implementation/workflow-edge.md` returns no line, and the batch-close text of both modes states that Step 7 stages by default and that `close_procedures_batch.py` takes no staging flag.
- AC-2 (`REQ-002`): the Step 6 sentence states the file-or-contract criterion, and two readers applying it to the same open Plan row and target-file list reach the same `Blocking?` value.
- AC-3 (`REQ-003`): `rg -n "where practical" skills/code-implementation/workflow.md` returns no line, and the bullet names `tools/check_docs_structure.py`.
- AC-4 (`REQ-004`): rows 22 and 31 equal the measured `wc -c` sizes, each carries a dated comment, and `git diff` of the file touches only those rows and comments.
- AC-5 (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`): `uv run python tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/run_validation_gates.py` exit 0, and `git diff --name-only` lists exactly the four target rows.

## Tests
- No test is added or changed: this Plan changes instruction text only, as the Issue's Testing Expectations state (`REQ-001` to `REQ-004`).
- `tools/check_skill_size.py` (`REQ-004`, AC-4, AC-5): fails a baselined workflow that grows past its row.
- `tools/check_skills_references.py` and `tools/check_skills_heading_cycles.py` (AC-5): keep headings and citations intact.
- `uv run python tools/close_procedures_batch.py --help` and `uv run python tools/manage_workitem_stage.py close-implementation --help` (`REQ-001`, AC-1): show which command accepts which flag.

## Documentation Impact
N/A: no `docs/*.md` describes these workflow sentences (`rg -ln "stage-only|where practical" docs/` returns no file). The change is limited to the files listed.

## Assumptions
- The two workflow ceilings may be re-recorded upward by the small growth of these edits, following the precedent in `tools/check_skill_size_baseline.txt` that a clarity change is accepted by re-recording its row with a dated comment; the header's "A ceiling, not a license" remains the owner's call (`UNK-02`).
- Only `skills/code-implementation/workflow.md` and `skills/issue-to-plan/workflow.md` have a ceiling row among the touched workflows; `skills/code-implementation/workflow-edge.md` is gated by the 20480 B limit with 2379 B headroom.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which decision rule the owner wants for an open ordering dependency | An owner preference; the Issue offers the file-or-contract rule only as a proposal | Adopted: the rule in `REQ-002`, flagged for owner review at Plan review; a different rule changes the wording of one sentence in `skills/issue-to-plan/workflow.md`, not the file set | False |
| UNK-02 | Whether the owner accepts re-recording two ceilings upward for a wording fix | An owner decision on the baseline header's "A ceiling, not a license" | Adopted: re-record with dated comments following the file's precedent; the alternative is to shorten other text of the same Step by the same bytes | False |
| UNK-03 | Which edited links outside `docs/` still need a manual check | The exact residual set is not enumerated | The procedure states the residual as "relative links in edited files outside `docs/`" and does not claim coverage beyond what `check_docs_structure.py` reads | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Modify | Low: three sentences of an edge file loaded only when a trigger holds | 8 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Medium: every issue-to-plan cycle reads Step 6 | 25 | High (99% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: every documentation cycle reads Step 6 | 23 | High (99% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Medium: the skill-size gate reads these rows | 18 | High (100% single author) | not applicable (not rsynced) |

## Design
- Replacement wording (proposal, finalized in the procedure): edge line 43 becomes "then run Step 7 for every completed member (`tools/close_procedures_batch.py` takes no staging flag and archives only members whose rows are `Completed`), then the Plan Execution Status update."; line 85 drops "with `--stage-only`"; line 189 becomes "(Step 7 stages the rename and commits nothing)".
- Step 6 (`issue-to-plan`): "(read those rows; this Plan needs them first when one of them changes a file in its `Implementation Target Files` or a symbol or contract a target row depends on)".
- Step 6 (`code-implementation`): "Edited relative links outside `docs/` resolve (`tools/check_docs_structure.py` covers `docs/`)."
- Architecture analysis: `N/A: no Python target file`; the readers of the four paths cite them by path only. Dependency graphing: the change list is the four rows. Historical analysis: the two workflows (25 and 23 commits in 30 days) and the baseline file (18) are the high-churn files, per `tools/fill_affected_areas.py`; the baseline row is edited once, last, to avoid collisions. Operational dependency inspection: `N/A: no service, port, database file, or package`. Consumer scan: `not affected` (no schema, API, constant, or symbol). Predictable fallout (checked in Step 3): skill size, the two workflows have 0 B headroom so the edits need the ceiling rows; pinned counts, `rg -n "where practical|judge whether" tests/` returns nothing; tool inventory, no tool added or removed; generated blocks, none.
- Rejected alternative: keep the flag text and only add a note. Rejected because the Step 7 text already says the flag is a no-op, so the note would restate it a third time.

## Implementation steps
1. **Phase 1: Batch-close wording**
   - [ ] In `skills/code-implementation/workflow-edge.md`, remove the no-op `--stage-only` at lines 43, 85, and 189 and state which call archives (`REQ-001`; `skills/code-implementation/workflow-edge.md`)
2. **Phase 2: Dependency criterion**
   - [ ] In `skills/issue-to-plan/workflow.md` Step 6, replace "judge whether this Plan needs them done first" with the file-or-contract criterion (`REQ-002`; `skills/issue-to-plan/workflow.md`)
3. **Phase 3: Link check**
   - [ ] In `skills/code-implementation/workflow.md` Step 6, replace "where practical" with the checker name and the manual residual (`REQ-003`; `skills/code-implementation/workflow.md`)
4. **Phase 4: Ceiling rows**
   - [ ] After the edits are final, set rows 22 and 31 of `tools/check_skill_size_baseline.txt` to the measured sizes with dated comment lines in the existing form; do not run `--update-baseline` (`REQ-004`; `tools/check_skill_size_baseline.txt`)
5. **Phase 5: Verification**
   - [ ] Run every Validation plan command and confirm `git diff --name-only` lists only the four rows. No deploy step: no `scripts/` or `config/` file changes (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `skills/code-implementation/workflow-edge.md`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/code-implementation/workflow-edge.md` | Wording sweep | `rg -n -- "--stage-only" skills/code-implementation/workflow-edge.md` | no line (AC-1) |
| `skills/code-implementation/workflow.md` | Wording sweep | `rg -n "where practical" skills/code-implementation/workflow.md` | no line (AC-3) |
| `skills/issue-to-plan/workflow.md` | Wording sweep | `rg -n "judge whether" skills/issue-to-plan/workflow.md` | no line (AC-2) |
| the two workflows and the baseline | Gate (skill size) | `uv run python tools/check_skill_size.py` and `--headroom` on the two workflows | exit 0, each row equals the measured size (AC-4) |
| all four target files | Gate (references, headings, whole diff) | `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/run_validation_gates.py` | exit 0 (AC-5) |
| all four target files | Diff scope | `git diff --name-only` | exactly the four rows (AC-5) |

- Validation baseline (checked in Step 5): `N/A: no Python target`.

## Risks
- **Risk**: the new Step 6 criterion mislabels a dependency as blocking or non-blocking → **Mitigation**: the criterion is flagged for owner review (`UNK-01`), it keeps the existing `Blocking?` semantics, and a wrong classification only reorders Plans, which `check_plan_target_overlaps.py` also reports.
- **Risk**: re-recording two ceilings upward weakens the size ratchet → **Mitigation**: the growth is under 150 B per file, each row carries a dated comment naming the cause, and `UNK-02` makes the decision visible.
- **Risk**: an edit renames a heading that another file cites → **Mitigation**: only sentences inside existing Steps change, and AC-5 runs the reference and heading-cycle checkers.
- **Risk**: sibling issues edit the same workflows and the baseline file concurrently → **Mitigation**: each later Plan re-reads current sizes (`Dependencies`), and this Plan edits each baseline row once, last.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the no-op `--stage-only` from the batch-close text | Completed | — | 20261219-191715 |  |
| 2 | State the open-dependency criterion in Step 6 of `issue-to-plan` | Completed | — | 20261219-191715 |  |
| 3 | Replace "where practical" in Step 6 of `code-implementation` | Completed | — | 20261219-191715 |  |
| 4 | Re-record the two workflow ceiling rows | Completed | — | 20261219-191715 |  |
| 5 | Run the validation plan commands and confirm the diff scope | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-190026_01_skills_code-implementation_workflow-edge.md.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261219-190026_02_skills_issue-to-plan_workflow.md.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261219-190026_03_skills_code-implementation_workflow.md.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261219-190026_04_tools_check_skill_size_baseline.txt.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-180136_wfopt003_ambiguous-instructions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-183938
- **Evidence revision**: 7b1d53eb1c0f1871156d20708600ff46d2afbfd0
- **Related target files**: `skills/code-implementation/workflow-edge.md`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `skills/code-implementation/workflow-edge.md` | 1, 5 | AC-1 | `tests/tools/test_manage_workitem_stage.py` |  |
| REQ-002 |  | `skills/issue-to-plan/workflow.md` | 2, 5 | AC-2 | N/A |  |
| REQ-003 |  | `skills/code-implementation/workflow.md` | 3, 5 | AC-3 | N/A |  |
| REQ-004 |  | `tools/check_skill_size_baseline.txt` | 4, 5 | AC-4 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-190026 -->
