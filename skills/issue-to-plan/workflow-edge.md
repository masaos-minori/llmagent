# Issue To Plan — Edge Cases

Sections of `workflow.md` that apply only to a minority of cycles, moved here verbatim. Load
this file only when the trigger written in the matching place of `workflow.md` holds, and
follow the section it names. The main workflow keeps every heading, so a citation by section
name still resolves there.

### Step 3: consumer scan

- **Consumer scan** (a change to a persisted schema, a public API, or a shared
  constant, a method that a mocked class gains or changes, or the removal or rename of a
  class, method, function, or field that other modules call or read): before Step 5, run
  `uv run python tools/scan_change_consumers.py --seed
  <seed>` once per changed symbol, column or table name, constant, or file, and record
  every candidate in the Plan's `Design` section as a target row, a reference row, or
  `not affected: {reason}` (format: `templates/plan.md`). The report lists candidates
  only, so a missing consumer is not evidence of absence; read its testmon state line.
  The scan is guidance and does not block the Plan.
- **Mocked methods**: for a class that tests mock, also run the search below once per gained or
  changed method, and classify each hit like a scan candidate. It finds mocks and hand-written
  fakes that do not name the class.

  ```bash
  rg -n "\.<method>(\.(return_value|side_effect|assert\w*|call\w*|await\w*))|\.<method> = |def <method>\(|[\"']<method>[\"']|\b<method>=(Async|Magic)?Mock" tests/
  ```

### Step 3: predictable fallout check

- **Predictable fallout check** (any Plan that adds code to a file, changes a list or
  inventory, adds or removes a tool, or adds text to a covered instruction file): before
  Step 5, check each item below and record the result in the Plan's `Design` section as a
  target row, a reference row, or
  `not affected: {reason}`. A hit found here becomes a row at freeze instead of a
  fallout amendment during implementation.
  - Module size: for a `scripts/` or `tools/` file that gains code, compare `wc -c
    <file>` with the 32768 B gate (`rules/tool-gates.md` `check_module_size.py` rows). A file
    that would pass the gate gets a split row for the extracted module.
  - Skill size: for a covered instruction file (`skills/`, `rules/`, `prompts/`, `templates/`,
    `routing.md`, `AGENTS.md`, `CLAUDE.md`) that gains text, run `uv run python
    tools/check_skill_size.py --headroom <file> [<file> ...]` and record size, ceiling, and
    headroom. When the planned growth exceeds the headroom, the Plan has a target row for the
    edge file that receives the text, or states the text the change replaces.
  - Pinned counts: search `tests/` for the changed list, table, or inventory and read the
    assertions on its length or count (for example a cited-node total). A test that pins
    the old count is a target row.
  - Tool inventory: an added or removed `tools/*.py` needs the `tools/TOOL_DESCRIPTIONS.md`
    row (`check_tool_descriptions_sync.py`).
  - Generated blocks: a change under a generated-reference domain needs the regenerated
    output (`generate_reference_table.py --check`).

### Step 5: baseline the acceptance criteria

- Before the freeze, run each command-based acceptance criterion once and record the result in
  the `Baseline` column of the Plan's `Validation plan`.
- A criterion the host cannot run is recorded as `Not run on host: {reason}; hand off to {who}`.
- Phrase a full-suite criterion as no new failure against
  `tools/known_test_failures_baseline.txt`, not as a fully passing run.
- A detector (stress loop, flake finder, new check) counts as evidence only if it fails before
  the fix.

### Step 5: design decisions (Path B only)

- **Design decisions (Path B only)**: when the Issue leaves a design choice open (a new
  module boundary, a public contract, a data or configuration ownership question), load
  `skills/python-design/SKILL.md` now (not in Step 0) and apply it narrowly: its Step 4
  decision entries, and Step 8's phase list and risks for those decisions only. Do not run
  its nine steps or write its Final Output document; the Plan is the single plan document.
  Record each decision (alternatives, compatibility impact) in the Plan's `Design` section,
  and a choice that stays open as an Unknown.

### Step 6: unknown and risk issue files

- Write any generated `issues/{timestamp}_unknowns.md` / `issues/{timestamp}_risks.md`
  file in English (see `SKILL.md` Core Execution Rules), same as the Plan. These names
  are a deliberate exception to `skills/issue-creator`'s `{timestamp}_{id}_{slug}.md`
  convention: they follow `templates/unknowns-issue.md` / `templates/risks-issue.md`. Optionally
  scaffold the empty file first with `uv run python tools/generate_workitem.py --kind
  unknowns` / `--kind risks` — it reproduces `templates/unknowns-issue.md` /
  `templates/risks-issue.md`'s current field order exactly. The tool refuses (non-zero
  exit, no write) on a base-path collision rather than auto-incrementing; on that
  refusal, retry once with `--seq {NN}` matching the zero-padded sequence rule below,
  not as a workflow failure.
  After a `0` exit, verify the output path(s) exist and contain
  the expected `## ` headings before filling them in (same as Step 5).
- Reuse the base timestamp from Step 5 (`date +%Y%m%d-%H%M%S`) for both files — MUST NOT
  regenerate.
- If either path already exists, apply the same lowest-available zero-padded sequence
  rule as Step 5 (`issues/{timestamp}_01_unknowns.md`, `issues/{timestamp}_01_risks.md`,
  ...). An existing file MUST NOT be overwritten.
  Step 5's 3-attempt bound applies: after 3
  collisions on either path, stop and report `Blocked: repeated filename collision —
  {path}`.
- Each generated Unknown or Risk issue MUST include a Traceability section (per
  `templates/unknowns-issue.md` / `templates/risks-issue.md` — a deliberately
  narrower field subset than `templates/traceability.md`'s, since these trace to
  exactly one Issue and one Plan): Source issue = current
  Issue path; Source plan = the Step 5 Plan file.

### Step 8b: overlap judgment

Read the other Plan's design and judge each finding that names this Plan as one of:
- **compatible**: record it in this Plan's `Assumptions`; when `Scope` mentions the other Plan at all, name it by title or id, never by a `plans/` or `issues/` path;
- **sequencing dependency**: record it in `Assumptions` and add a structured `Depends on` bullet for the other Plan in `Scope`, never a path in the prose `Dependencies` line — `tools/compute_plan_dependency_order.py` reads every `plans/` or `issues/` path in that line as a dependency on phase `all`;
- **conflict** (the two designs contradict each other on that file): set `Freeze status`
  back to `Draft` (a conflicting scope is not validated), report
  `Blocked: conflicting Plan {path} — {description}`, and leave the Issue in `issues/`
  until the user decides the order or scope. (Setting `Draft` is this skill's own rule;
  `rules/workflow-lifecycle.md` does not define it.)

`plan-to-implementation-procedure` Step 2 runs the same tool, so an overlap missed here
would only surface after the Plan is frozen and consumed.

### Step 8c: re-entry after a failed Step 8

If Step 8 reports `Fail` or `Partial`, resume from the Step matching the failure's cause,
not from Step 5 (full Plan regeneration), unless the cause is shown to invalidate multiple
sections:

| Failure cause | Re-entry Step |
|---|---|
| A Requirement field is unmapped | Step 4 (Issue→Plan field mapping) |
| A Requirement is untraceable | Step 7 (Requirement Traceability) |
| An `Implementation Target Files` row fails Plan Freeze validation, or the section's additional checks fail (path in both sections, non-file row) | Correct that row per `rules/workflow-lifecycle.md`'s Revalidation procedure, then re-run only this Step's freeze check |
| The section is not `Frozen` for any other reason (e.g. a row remains `Needs confirmation`) | Resolve the cause per `rules/workflow-lifecycle.md` Initial validation (re-verify, correct, or route to `Unknowns`), then re-run Step 8b |

A not-`Frozen` Plan is never a terminal state for the Issue: MUST NOT proceed to Step 10 or
move the Issue to `issues/done/`. The Issue stays in `issues/`, and Step 8 is re-run
(8a and 8b) after each correction until it reports `Pass`. If the 3-cycle bound above is
reached, report `Blocked`; the Issue still stays in `issues/`, and a later run may
re-enter at Step 8 against the existing Plan instead of regenerating it.

Corrections are scoped to the affected section(s) by default.

If Step 8 (or an earlier Step's revalidation) requires correcting the Plan document via
Edit, see `rules/workflow-lifecycle.md` Plan-Document Correction Handling for whether
`AGENTS.md` Rollback Directive applies (it does not) and how a repeated-correction risk is
bounded instead.

### Step 9: full report

Use this report when the cycle had any deviation, was the no-Plan case, or was the existing-Plan case.

When no Plan was generated this cycle, report only: the Issue path; the case (`already
resolved / no longer applies` with the supporting evidence, or `existing Plan` with that
Plan's path and its `Frozen` read-back); and the Issue pending move. The Plan-specific
fields below do not apply.

Otherwise report: generated Plan path; generated Unknown/Risk files (or `None`); number of
Requirements; number of `Implementation Target Files` rows; Path A/B classification
(one word; rationale is in the Plan's Design section, MUST NOT restate);
information-completeness result; traceability result; `Implementation Target Files`
freeze status (`Frozen` / not `Frozen` with reason); overlaps with other Frozen Plans and
their Step 8b judgements (or `None`); unresolved items count; the Issue pending move; and
next steps. Next steps: the Plan, any Unknown/Risk files, and the moved Issue are
uncommitted (the rename is staged), so `git-commit-and-sync` commits them together; then
`plan-to-implementation-procedure` takes the Plan. For a `Blocked` cycle, list what the
user must decide. MUST NOT restate the Requirement Traceability evidence-classification
breakdown (already in the Plan's table).

### Direct route

The default route for a Path A Plan of at most 3 target rows: it is implemented from the Plan
alone (no `plan-to-implementation-procedure` stage). Use `procedure` only for an open design
decision, an interface or schema change, or another reason you can state, and write it on the line:
`**Implementation route**: procedure - {reason}`. Every Plan records `**Task path**`; a small Path A
Plan without a route line, or with a reason-less `procedure`, is a `direct-route` finding.

- Entry condition (all of): `**Task path**: A`, `**Implementation route**: direct`, at most 3 target
  rows, `**Freeze status**: Frozen`, and no `Blocking? = True` Unknown. The author asserts that no
  interface or schema changes; the tool checks the rest (`tools/check_workitem_structure.py`).
- Write the two route fields as single lines under `**Freeze status**` and add `### Direct route
  details` right after the target table, one bullet per target row:
  `` - `{path}`: location: {where}; method: {how}; validation: {command} ``.
- The Plan's `### Execution Status` rows are the only progress record. `close-plan` refuses a direct
  Plan with a `Pending`, `In Progress`, or `Blocked` row.
- Next phase: `skills/code-implementation/workflow-direct.md`. Do not run
  `plan-to-implementation-procedure` on it.
