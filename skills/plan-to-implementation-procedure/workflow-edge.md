# Plan To Implementation Procedure — Edge Cases

Sections of `workflow.md` that apply only to a minority of cycles, moved here verbatim. Load
this file only when the trigger written in the matching place of `workflow.md` holds, and
follow the section it names. The main workflow keeps every heading, so a citation by section
name still resolves there.

### Non-conforming Plan structure

Applies when `tools/check_workitem_structure.py --file {plan_path}` reports
`missing-section` findings (the Plan lacks a section `templates/plan.md` requires, e.g. `Implementation
Target Files` or `Traceability`).

MUST NOT silently proceed on an incomplete Plan, and MUST NOT silently report `Blocked`
without offering the choice — ask the user which path to take for this Plan:

- **(a) Blocked, refer back to `issue-to-plan`**: stop this cycle and report `Blocked:
  Plan missing required section(s): {list}` (structural completeness is
  `issue-to-plan`'s responsibility).
- **(b) Correct in place, with the user's explicit approval**: only when the user
  explicitly approves for this specific Plan, rewrite `plans/{filename}.md` (via
  Write/Edit) to add the missing section(s), grounding every added claim (Requirements,
  Implementation Target Files rows, Traceability values) in repository evidence per
  Step 3a's Adversarial Verification procedure below — MUST NOT fabricate a Requirement,
  a Source issue path, or a Target File row that cannot be traced to the Plan's own
  prose or its source issue. Re-run `tools/check_workitem_structure.py --file
  {plan_path}` after the rewrite and confirm zero findings before proceeding to Freeze
  validation (this Step's next bullet).

MUST NOT default to (b) without asking (silent correction here would mask an upstream `issue-to-plan` defect).

### Step 3b: reverted Plan timestamp marker

If `plans/{filename}.md` is reverted (in whole or in part) during an active Step 3
pass for any reason, the existing timestamp marker line (format:
`<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: {timestamp}
-->`) MUST be preserved — re-add it if a full-file revert removed it. MUST NOT let it
silently regenerate with a new value: a still-pending row's later
`generate_workitem.py` call would then mint a different timestamp than earlier rows in
the same pass, breaking the "one shared timestamp per pass" guarantee.

### Step 3c: existing output path

- If the resulting path already exists, this can only mean an interrupted cycle is
  being resumed and the classification above did not treat it as covering this row
  (e.g. stale or partial-scope content) — it MUST NOT be overwritten. Stop and
  report `Needs confirmation` for this row instead. The tool's own collision
  refusal is the same signal, not a separate failure mode.
  This `Needs confirmation` is terminal for this cycle: MUST NOT
  re-attempt the row within the same pass. Report it once and continue with the
  remaining rows; the row has no document, so Step 4's move gate does not hold. A
  human must resolve the interrupted-cycle state (confirm whether the
  existing file is stale, partial, or covers the row — a stale file is removed as that single file) and then re-invoke this skill.

### Step 3c: stale mismatch classification

- Apply this to each mismatch `tools/detect_stale_references.py` reports for a document written in Step 3c. For each mismatch:
  (1) a name, import, or target file this document creates — add `(new)` after it via `tools/mark_procedure_new_symbols.py`
  (see `templates/implementation-procedure.md` Notes); (2) a name that only a
  sibling procedure of this Plan marks `(new)` — the tool resolves a name declared by an
  earlier-`seq` sibling and prints a `resolved from sibling` line naming the declaring
  document, so it is not a mismatch and needs no Assumptions note (the note is needed
  only when the tool was run with `--no-siblings` or the document has no `Source plan`);
  a name declared only by a later-`seq` sibling stays a mismatch with that sibling named
  in its detail, and is corrected here (reorder the rows or move the declaration);
  (3) anything else is a stale reference — correct the
  document and re-run. The tool checks a companion's `(new)` marks and line citations
  against the companion, not against the primary target.
- For a whole Plan, `uv run python tools/finalize_procedures.py {plan_path}` runs the stale, structure, and Plan coverage checks, prints only failures, and classifies each `symbol_missing` name as `created here`, `not a code symbol`, or `ambiguous`; add `--apply` (after `--dry-run`) to apply only the unambiguous actions. An `ambiguous` name is corrected by hand under (3).

### Step 3c: additional target file discovery

- If investigation reveals that implementing this row requires modifying a file not
  listed in `Implementation Target Files`, this is an **additional target file
  discovery** — stop immediately and report `Blocked: additional target file
  discovered — {path}`. MUST NOT generate a procedure document for this or any further
  row until the Plan has been amended and revalidated/re-frozen per
  `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
  Freeze). Amend through `uv run python tools/amend_plan.py {plan_path} --file {path}
  --responsibility ... --reason ... --requirement {REQ-ID} --evidence ... --tests ...
  --step {N} --class fallout|scope` (add `--dry-run` first to preview every edit): it
  appends the new `Implementation Target Files` row after the last existing row —
  never inserted earlier, so no existing row's `seq` changes — with evidence and a
  Requirement link, edits the other Plan sections consistently, re-checks the four
  Freeze criteria for the row (`Draft` on a failure), and prints the structure,
  path-audit, and overlap checks. State the class per `rules/workflow-lifecycle.md` Plan
  Amendment Approval Classes: for a fallout amendment, amend without asking
  and report it afterward (file, class, reason); for a scope or behavior change, a new requirement,
  or a removed row, stop `Blocked: additional target file discovered — {path}` and
  ask before amending. Once re-frozen, resume this same session's cycle from Step 3c at the row
  that discovered the gap — MUST NOT restart from Step 2's Revalidation (already
  satisfied by the re-freeze) or from row 1.

### Step 3c: Plan Gap

- If investigation instead reveals that this row's approach needs to change but no
  additional file is involved, MUST NOT add the change to the generated document.
  Report it as `Plan Gap: {description}` and ask the user for the scope decision, which
  belongs to a Plan revision, not this workflow. Once decided, correct the Plan (see
  Allowed file operations); if a file row changed, re-validate and re-freeze it per
  `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze). Then
  re-invoke this skill: Step 3c's classification resumes only the unfinished rows.

### Step 3c: gated Plan marker

- When the user chose to proceed with a gated Plan in Step 2, start the Notes cell of each
  pending row of every generated document with `Gated: {blocking path} phase {N or all}
  - {reason}`, as `templates/execution-status.md` defines it: write it while authoring
  the document, or with `set-step-status implementation-procedure {procedure_path} --step {N}
  Pending --notes "Gated: ..."` only while that row's Notes is empty (the call appends).
  The owner decides the order and clears the marker, not this workflow.

### Step 4: append_plan_work_items.py

`uv run python tools/append_plan_work_items.py {prefix} {plan_path}` verifies one document
per code or standalone row, companion coverage and exclusivity, one target file per document,
`Pending` Execution Status, and the release unit each document names against the Plan's
`### Release units`, then writes the `### Work Items Created` rows (`--dry-run` writes nothing).

It does not check, so these Step 4 checks still apply (by hand, or `tools/finalize_procedures.py`):
- `tools/check_workitem_traceability.py --plan-coverage`;
- that no file outside `Implementation Target Files` was added;
- the Plan's `### Execution Status` updates (`manage_workitem_stage.py set-step-status`);
- the `Needs confirmation` caveats in each document's `Assumptions`.

It reads backticked `File Path` cells, takes the phase check from the Plan's `### Release units`
(a document naming a unit needs that unit declared and the row cited in one of its phases; a
document with `N/A` needs the row's citing phases outside every unit), counts any backticked
path in `Implementation steps`, and skips a row already covered by an earlier document of the
same Plan (same `Source plan` file name, the row as target or companion, under
`implementations/` or `implementations/done/`).

A finding is a real coverage failure and is `Blocked` per Step 4, not a reason to edit by hand;
the direct edit is for a run where the tool is unavailable.

### Step 4: manual verification

When `append_plan_work_items.py` and `check_workitem_traceability.py --plan-coverage` are
unavailable, verify by hand that:
- every `Implementation Target Files` row is covered by a document (`Already implemented`,
  `Partially implemented` by an existing document plus this cycle's remainder, or newly
  created); a row that ended `Blocked`, `Plan Gap`, or `Needs confirmation` without a
  document fails;
- the number of rows equals the number of rows covered (each counted once, companions
  included), and the documents generated this cycle number at most one per code or standalone row;
- every document generated this cycle maps back to exactly one row plus its companions, and
  no companion is also the target or a companion of another document;
- no document modifies more than one file except its companions (`Implementation > Target
  file` names one path; every other changed file is in `### Companion test files`);
- every Execution Status step of each new document is `Pending`.

### Final report: full form

Use this form when the cycle had any deviation named in `workflow.md` Final report.

The one-line progress
format above stays for step-by-step updates; the final report adds:

- the Plan path and its outcome (`moved to plans/done/` or `Blocked` with the cause);
- the generated documents in `seq` (execution) order, as paths;
- rows skipped as `Already implemented` (with the matched document) and rows
  `Partially implemented` (with the existing document the new one references);
- each non-blocking `Needs confirmation` caveat, each `Plan Gap`, and each uncovered row
  with its next action for the user;
- every edit made to the Plan in Step 3a (which sections, and why), the Plan steps treated
  as unmapped in Step 4, and any Plan-level overlap found in Step 2;
- each gated procedure with its blocking item (empty when the Plan is not gated);
- the next step: run `code-implementation` over the documents in `seq` order.
