# Plan Output Template (Canonical)

Use this exact Markdown structure when generating `plans/{timestamp}_{id}_{slug}.md` (`{id}` and
`{slug}` are the source Issue filename's; `plans/{timestamp}_{NN}_{id}_{slug}.md` on a collision) in the
`issue-to-plan` workflow (see `skills/issue-to-plan/workflow.md` Step 5). Do not omit
any section. Write every section's body text in English, regardless of the chat
language (see `skills/issue-to-plan/SKILL.md` Core Execution Rules).

```markdown
## Goal
- [Clear statement of what the program will achieve and what problem it solves]

## Priority
High / Medium / Low

## Scope
- **In-Scope**: [List of explicit items to be implemented]
- **Out-of-Scope**: [List of items explicitly excluded from this task]
- **Dependencies**: [The Issue's Dependencies, including fix order against sibling issues or plans; `N/A: none` if there are none. Write each ordering dependency as the `Depends on` bullet below; write each other mention by title or id — this line never names another Plan or Issue by a `plans/` or `issues/` path. Canonical
  per-file implementation order lives in `Implementation Target Files` row order; this line
  and its `Depends on` bullets record only ordering between Plans and Issues]
  - **Depends on**: {plans/ or issues/ path} | phase {N or all} | {reason}  [one bullet per dependency on another Plan or Issue, `phase` is a step number of that Plan or `all`; omit when `N/A: none`; a Plan that must wait for another Plan or Issue records it as this bullet, and the prose line above never names another Plan or Issue by path — a compatible overlap or a sequencing-only note names it by title or id]

## Background
[Why this requirement exists]

## Problem
[The concrete problem being solved]

## Reason for Change
[Why this change is needed now]

## Implementation Intent
[High-level approach, without prescribing exact code]

## Requirements
- `REQ-001`: [...]
- `REQ-002`: [...]

## Implementation Target Files
**Freeze status**: Draft

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| | | | | | | |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| | | |

## Acceptance Criteria
[Verifiable completion criteria, each referencing a Requirement ID]
- `AC-1` (`REQ-001`): [Criterion]

## Tests
[Testing expectations, each referencing a Requirement ID; one test for each branch the design adds]

## Documentation Impact
[State whether `docs/*.md` must be updated for this Plan, and which Requirement(s)
drive it. Name the target doc via `docs/00_index.md`'s "Document References by Task"
table (or `routing.md` Docs → task mapping for new modules) — do not hardcode doc
filenames here, they change as docs are split. Use `N/A: {short reason}` if no doc
requires updating.]

## Assumptions
- [List any technical or domain assumptions made during analysis]

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | | | | |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| | | | | | |

## Design
[Architecture/design decisions, grounded in Step 5 analysis]

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Step description (Requirement ID; File Path from Implementation Target Files)
2. **Phase 2: Core Logic Implementation**
   - [ ] Step description (Requirement ID; File Path from Implementation Target Files)
3. **Phase 3: Verification**
   - [ ] Step description (Requirement ID; File Path from Implementation Target Files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| | | | | |

## Risks
- **Risk**: [Description] → **Mitigation**: [Description]

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| — | — | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: {path}
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: {timestamp}
- **Evidence revision**: {sha} — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.
```

## Guidance for the sections of the skeleton

The generated Plan carries only the structure and the placeholders; the instructions for filling
a section live here, not in the Plan. Read them when a Plan is being written.

### Implementation Target Files

`**Freeze status**` starts as `Draft`. Set it to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- Record a checker baseline file whose rows record a size ceiling (for example
  `tools/check_module_size_tools_baseline.txt`, `tools/check_skill_size_baseline.txt`) as its
  own row when a change moves a baselined file's size in either direction; a shrink
  MUST tighten the row in the same change rather than leave the checker's advisory report
  unactioned. The rule covers a recorded size ceiling, not an allow-list baseline its owning
  tool gates by owner approval.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.
- Write `itself` in a test file's `Related Tests` cell when that test file is its own target:
  a test file is never its own companion, so a cell that names only itself contributes no
  reference, whether it holds `itself` or the row's own path.
- Verification class: `**Verification class**: independent - {reason}` or `standard` under
  `**Freeze status**` (`rules/workflow-lifecycle.md` "Independent verification").
- Task path and route: every Plan records `**Task path**: A` or `B` as a single line under
  `**Freeze status**`. `direct` is the default for a Path A Plan of at most 3 rows: add
  `**Implementation route**: direct` and a `### Direct route details` section right after the table
  with one bullet per row:
  `` - `{path}`: location: {where}; method: {how}; validation: {command} ``. A Plan that needs
  procedure documents writes `**Implementation route**: procedure - {reason}`.
  `tools/check_workitem_structure.py` checks both, and the `direct` entry condition: at most 3 rows,
  `Frozen`, no `Blocking? = True` Unknown.

Readers of the columns (a cell that no tool parses is free text, but every cell keeps the backticked paths it has):
- `File Path`: every Plan and procedure tool through `target_rows` (`tools/_workitem_markdown.py`), `tools/audit_plan_target_paths.py`, `tools/check_plan_target_overlaps.py`.
- `Change Responsibility`: `tools/fill_affected_areas.py` (leading `Create`, `Delete`, or `Modify`), `tools/audit_plan_target_paths.py` (it reads the row text after the path, so a path that does not exist needs a create or new hint there, normally written leading this cell), `tools/generate_repeated_procedures.py` (identical texts across rows), `tools/amend_plan.py`.
- `Reason for Modification`: `tools/amend_plan.py` (non-empty) and the Freeze criterion "requires modification".
- `Related Requirement / Acceptance Criterion`: `tools/check_plan_target_rows.py`, `tools/generate_requirement_traceability.py`, `tools/amend_plan.py`, and the Freeze criterion "linked to a requirement".
- `Repository Evidence`: no table parser reads it; `tools/check_evidence_freshness.py` and `tools/check_plan_citations.py` read the backticked paths and citations of the whole Plan, `tools/amend_plan.py` requires it non-empty, and the Freeze criterion "supporting evidence" applies.
- `Related Tests`: `tools/_workitem_citation_check.py`, `tools/check_workitem_traceability.py`, `tools/backtick_plan_related_tests.py`, `tools/propose_step_mapping.py`, `tools/generate_requirement_traceability.py`.
- `Validation Status`: the Freeze criteria only; no tool.

Cell size: write `Change Responsibility` and `Reason for Modification` as one sentence each that names the code location, not the Background. Write `Repository Evidence` as citations (path, line, symbol) that end with the `(checked in Step N)` tag, not as narrative. State a requirement's text only in `Requirements`; the table cell holds its id.

### Reference Files

Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

### Affected areas

`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

### Acceptance Criteria

Write each criterion as a bullet that starts with `AC-n` (backticks optional) and names its `REQ-n`.
`tools/generate_requirement_traceability.py` reads no other form.

### Implementation steps

Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

A step that can be carried out only after the change is pushed, such as reading the CI run of the
pushed commit, is not a Plan step, and neither is a deployment: once every procedure is archived,
`--archived-status` reports an unfinished row. Report it as a next step of the cycle instead.

Start each checklist item with an accepted first verb; `tools/propose_step_mapping.py` reports
the step as `uncertain` otherwise.

- Accepted modify verbs: add, create, write, edit, replace, remove, delete, rewrite, set, update, change, extend, reword, move, rename, fix, repoint, retarget, retype, inline, drop, insert, implement, shorten, fold, state, describe, append, split, merge, register, name, retire
- Accepted check verbs: run, confirm, verify, check, record, hand off, deploy, deployment, wait, compare, measure, read, review, list, present, ask, re-run

### Validation plan

`Baseline` holds the result of running the command once before the freeze, or `Not run on host:
{reason}; hand off to {who}`. See the baseline section of
`skills/issue-to-plan/workflow-edge.md`.

### Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. The default rows are for a freshly generated Plan: replace
them with the Plan's actual steps once Implementation steps are broken down.

## Notes on filling "Implementation Target Files" and "Reference Files"

See `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)
for the full validation procedure (what "exists", "requires modification", "has
supporting evidence", and "linked to a Plan requirement" mean per row, and how the
section is marked `Frozen`). Populate these two sections from `issue-to-plan`
`workflow.md` Step 3's inspection findings — a file inspected only to confirm current
behavior or a dependency belongs in `Reference Files`, not `Implementation Target
Files`.

For a persisted-schema, public-API, or shared-constant change, or the removal or rename
of a symbol that other modules call or read, record each candidate
from `tools/scan_change_consumers.py` in the `Design` section as a target row (added to
`Implementation Target Files`), a reference row (added to `Reference Files`), or
`not affected: {reason}`. The scan lists candidates only; the procedure is in
`skills/issue-to-plan/workflow.md` Step 3. Record the results of that step's predictable
fallout check (module size gate, skill size ceilings, pinned counts, tool inventory,
generated blocks) the same way.

## Notes on filling "Affected areas"

Populate Churn/Bus Factor from the workflow's Step 5 historical analysis and Blast
Radius from Step 5's dependency graphing — mark `N/A` if Path A skipped that analysis.
Fill `deploy.sh Impact` per `rules/skill-runtime.md` Change-impact table — always state it
explicitly. Naming the target doc for a required documentation update belongs in the
"Documentation Impact" section above, not here.

## Notes on Path A collapse

All 22 `##` headings above stay in every Plan. A Plan classified Path A (see
`skills/issue-to-plan/SKILL.md` Routing) MAY write the body of a section listed under (a)
as a single `N/A: {short reason}` line, only under the condition in
`skills/issue-to-plan/workflow.md` Step 4: the Issue has no content for the section or its
content is carried in a named other section, and the collapsed line keeps any statement
the workflow requires of that section (for example the `deploy.sh Impact` value of
`Affected areas`). Path B Plans fill every section.

Audit basis (2026-10-24): for each section name, `rg -F` over
`skills/plan-to-implementation-procedure/`, `prompts/02_plan-to-implementation-procedure.md`,
`skills/code-implementation/`, `rules/`, and `tools/*.py`.

(a) Collapsible: no downstream consumer found that reads the section by name.
- `Goal`, `Priority`, `Problem`, `Reason for Change`, `Implementation Intent`,
  `Documentation Impact`, `Affected areas`, `Design`, `Tests`, and the Plan's own
  `Validation plan`. The `Validation plan` that `skills/code-implementation/workflow.md`
  reads is the implementation procedure's, not the Plan's.

(b) Must stay filled, with the consumer that reads each:
- `Scope`: Dependencies (`skills/plan-to-implementation-procedure/workflow.md` Step 2); the
  `Depends on` lines are read by `tools/compute_plan_dependency_order.py`.
- `Background`, `Requirements`, `Acceptance Criteria`, `Assumptions`, `Risks`: corrected or
  extended by `plan-to-implementation-procedure` Step 3a; `Assumptions` records overlap
  judgments; `Risks` holds the blast radius (`rules/toolchain.md`); `Requirements` and
  `Acceptance Criteria` are the link targets of the Freeze check
  (`rules/workflow-lifecycle.md`).
- `Implementation Target Files`, `Reference Files`: Plan Freeze and procedure generation
  (`rules/workflow-lifecycle.md`, `tools/generate_workitem.py`,
  `tools/check_plan_target_overlaps.py`).
- `Unknowns`: the `Blocking?` column (`plan-to-implementation-procedure` Step 2).
- `Implementation steps`, `Execution Status`: step-to-procedure mapping
  (`plan-to-implementation-procedure` Step 4, `tools/manage_workitem_stage.py`).
- `Traceability` and `Requirement Traceability`: `Source issue` and requirement links
  (`tools/check_workitem_traceability.py`).

Name every file a claim relies on in its `Repository Evidence` cell, in backticks:
`tools/check_evidence_freshness.py` derives the files the `Evidence revision` covers from the
backticked paths of the Plan, and a claim that relies on an unnamed file is verified in full by a
later phase. A line number in a citation is a hint: put the symbol or quoted content next to it
in the same cell, because that identifies the location after the file shifts;
`uv run python tools/check_plan_citations.py {plan} --drift` reports a citation whose symbol is no
longer at the cited line.
