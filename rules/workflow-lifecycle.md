# Workflow Lifecycle Rules (Shared: issue-to-plan, plan-to-impl-procedure; in part code-implementation)

Applies to document-generation workflows: issue-to-plan, plan-to-impl-procedure.
code-implementation also uses Target Validation, Plan Amendment Approval Classes, the Correction-and-Recheck Cycle Bound, and Independent verification.

## Global Safety Restrictions

Apply `rules/ai-execution.md` Global Safety Restrictions (Base) and Sequential Target
Processing (Base). Additionally, for document-generation workflows: do not change
implementation behavior during document-only phases — record the needed behavior change as a
Requirement in the generated Plan/implementation procedure document for a later, dedicated
implementation phase to apply.

## Session worktree and claim

Applies to every cycle that writes files, in any skill. The commands for running a cycle in
the worktree are in `skills/git-commit-and-sync/workflow-edge.md` "Parallel session worktree".

- **When**: before the first file write of a cycle. A read-only cycle needs none.
- **Claim**: `git fetch`, then `git worktree add -b work/{id} <dir> origin/master` with `<dir>`
  outside the repository; `{id}` is the work item id, else a short description of the change.
  If it fails because the branch exists, stop and report the branch, its worktree
  (`git worktree list`), and its last commit. Never remove or reuse another session's claim.
- **Own claim**: the session that created the branch keeps using it for later cycles of the
  same item (`git worktree add <dir> work/{id}` when the worktree was removed). A session that
  cannot tell that it created the branch treats it as another session's.
- **Release**, only for the session's own claim and only after its pull request is merged: in
  the worktree, `git fetch` and `git rebase origin/master` (a rebase merge gives the commits new
  ids, so the applied ones drop out); then `git worktree remove <dir>` without `--force`; then
  update the main tree as **Main tree** states; then `git branch -d work/{id}`. If the rebase
  reports a conflict, run `git rebase --abort`. If any of these refuses, report it; never
  `git rebase --skip`, `-D`, or `--force`.
- **Main tree**: after a release, and before a cycle reads work items from the main tree, run
  `git fetch` and `git merge --ff-only origin/master` there while `master` is checked out. If it
  is not, or the merge refuses, change nothing and report the behind count
  (`git rev-list --count HEAD..origin/master`). Never `reset`, `stash`, or rebase the main tree.
- **Not merged**: keep the branch and report that the claim stays.
- The claim is local, so only sessions that share this clone see it.

## Workflow Phase Definition

Each workflow file must explicitly define:
- **workflow phase** name (e.g., issue-to-plan)
- **input path** pattern (e.g., `issues/{filename}.md`)
- **output path** pattern (e.g., `plans/{timestamp}_{id}_{slug}.md`)
- **archive path** pattern (e.g., `issues/done/`)
- **allowed file operations** (what may be created/moved/modified)

## Target Validation (Step 1)

Applies to any target-file-cycle workflow's own Step 1, including `code-implementation`
(target files under `implementations/`), not only the two document-generation workflows
named in this file's title.

- Target file(s) are provided by the user (one path per file).
- If multiple target files specified, process in filename (lexicographic) order.
- If no target file specified, stop and ask the user to specify one or more.
- If any specified file does not exist, stop immediately and report which file(s) are missing.
- Do not start processing any file until all specified paths are confirmed to exist.
- Do not read files under the archive directory (e.g., `issues/done/`, `plans/done/`, `implementations/done/`).

## Plan-Document Correction Handling

`AGENTS.md` Loop Prevention > Rollback Directive does not apply to correcting a Plan or procedure document after adversarial verification: the correction is the intended mechanism, an explicit exception per `rules/ai-execution.md` Instruction Precedence. Repeated correction of the same field without new evidence is bounded by the Correction-and-Recheck Cycle Bound below.

### Correction-and-Recheck Cycle Bound

Applies to any workflow step that corrects an upstream/target document (a Plan, or an
implementation procedure document) in response to an adversarial-verification finding, then
re-runs that same verification against the corrected text — currently `issue-to-plan` Step 2
(Plan correction), `plan-to-implementation-procedure` Step 3a (Plan correction), and
`code-implementation` Step 3b (implementation procedure document correction).

A single row/target's correction tolerates at most 3 consecutive correction-and-recheck
cycles — the same 3-attempt bound as `AGENTS.md` Loop Prevention > Attempt Limit, applied to
correction cycles specifically, not a separate workflow-specific value. If a clean pass (no
new finding) is not reached within that bound, stop and report `Blocked: {artifact} requires
more than 3 correction cycles — {summary of all remaining unresolved findings}` rather than
continuing to patch — the summary must list every remaining unresolved finding, not just the
most recent one.

## Implementation Target Files Validation (Plan Freeze)

Applies to a Plan's `Implementation Target Files` and `Reference Files` sections
(`templates/plan.md`).

### Initial validation (issue-to-plan, Step 8)

Before a Plan's `Implementation Target Files` section may be marked `Frozen`, confirm
for every row:
- **Exists**: the file path exists in the repository, confirmed via Read or an
  equivalent repository tool — or, for a file not yet created, its Change
  Responsibility leads with a create keyword or names a new file, and its directory exists.
- **Requires modification**: Reason for Modification states a concrete change to this
  file's content — a file that is only read, not changed, belongs in `Reference Files`
  instead, not here.
- **Has supporting evidence**: Repository Evidence cites a concrete, checkable location
  (file:line, symbol name, or command output) — not left blank or stated as assumed.
- **Linked to a Plan requirement**: Related Requirement / Acceptance Criterion cites a
  Requirement ID or Acceptance criterion already defined elsewhere in the same Plan —
  not a placeholder, and not an ID absent from the Plan.

A row's `Validation Status` is `Verified` only when all four checks above pass;
otherwise `Needs confirmation`. A `Needs confirmation` row MUST be resolved
(re-verified, corrected, or routed to `Unknowns` if genuinely blocking) before the
section may be marked `Frozen` — do not freeze a section with any `Needs confirmation`
row.

Additionally, before freezing: no file path may appear in both `Implementation Target
Files` and `Reference Files`; no row in either section may be a directory, glob
pattern, component/module name, file group, or vague phrase (e.g. "related files", "as
necessary").

Once every row is `Verified` and the above additional checks pass, set the section's
`Freeze status` to `Frozen`. This makes the table the sole authoritative source of
implementation scope for the Plan — `Implementation steps`, `Acceptance criteria`, and
every downstream `plan-to-implementation-procedure` document MUST reference only file
paths listed here.

### Revalidation (plan-to-implementation-procedure, Step 2)

Before generating any implementation procedure document from a Plan, re-run the four
checks above against the current repository state — the Plan may have been frozen
earlier in the same session or in a prior session, and repository state can have
changed since. If a row that was `Verified` no longer passes:
- Correct the Plan document (per the workflow's own adversarial-verification
  correction procedure) and re-run this validation for the corrected row(s) before
  proceeding.
- Do not silently proceed on a row that fails revalidation.

If, during per-target-file work, a file not listed in `Implementation Target Files` is
found to require modification, this is an **additional target file discovery** — stop
immediately, report `Blocked`, and do not generate any further implementation
procedure document until the Plan has been amended (the new row added, with evidence
and a requirement link) and this validation has been re-run and the section re-marked
`Frozen`.

### Plan Amendment Approval Classes

- **Fallout** — a file added only to keep existing behavior, tests, inventories, or
  checkers working. The executor MAY amend the Plan without asking first, and MUST report
  it afterward, naming the file, the class, and the reason.
- **Scope or behavior change** — a change to scope or behavior, a new requirement, or a
  removed row. The executor MUST obtain approval before the amendment is made.

## Independent verification

- **Class** `independent`: a target row or a requirement changes a security check (authentication,
  authorization, path or command allow and deny rules, input or secret filtering, sandboxing) or
  persisted data (schema, migration, or code that writes, deletes, or rewrites stored records).
  Every other Plan is `standard`.
- The Plan records it as `**Verification class**: independent - {reason}` (or `standard`) under
  `**Freeze status**`. A missing line means `standard`.
- `code-implementation` has a separate agent verify an `independent` change and states the outcome
  in its final report (`skills/code-implementation/workflow-edge.md` "Independent verification").
- In a cycle of this pipeline, write no code before the Plan exists.

## Requirement Reference Format

When a generated document (an Unknown/Risk issue file, an implementation procedure
document, or any other downstream artifact) needs to point back to a Plan Requirement,
cite its Requirement ID (e.g. `REQ-003`) and a short, one-clause purpose — do not paste
the Plan's full Requirement description text.

## Evidence-Only vs. Target Files

A file read only to confirm current behavior or a dependency — never modified — is not
a target file, regardless of which downstream artifact is being produced. It belongs in
that artifact's evidence/reference-file listing (e.g. a Plan's `Reference Files`), never
in its modification-target listing (e.g. a Plan's `Implementation Target Files`, or an
implementation procedure document's `Target file`) — mention it only as a reference or
verification dependency.

## Output Validation

- Determine timestamp by running: `date +%Y%m%d-%H%M%S`
- Save output document to the defined output path.
- Use the workflow's required section structure.

## Validation Reporting

- After generating output and before archival, report using the final-report structure of
  `rules/ai-execution.md` Progress Reporting (Base), which owns the `Status` values:
  - `Output: {generated file path}`
  - `Validation: {result}`
  - `Unresolved items: {items or None}`
  - `Pending move: {source file to be moved}`
- No human approval gate exists on this move — proceed to the Archival Move once the
  workflow's own required validations (information completeness, and any other
  Step-defined checks) report `Pass`, without stopping to ask the user for approval.
- Do not move the source file before its required validations report `Pass`.
- Do not start the next target file before the current file's move completes.

## Archival Move

- Once required validations report `Pass`, move the source file to the archive directory
  (`issues/` → `issues/done/`, `plans/` → `plans/done/`) using `git mv` only. Do not use `mv`,
  `cp` + `rm`, file-copy APIs, or any other fallback. If `git mv` fails, report `Blocked`.

Before running the move, verify all of the following:
- information completeness is `Pass`
- all other required validations from earlier steps are `Pass`
- (`issue-to-plan` only) the generated Plan's `Implementation Target Files` `Freeze status` reads `Frozen` and the cycle's status is not `Blocked` / `Needs confirmation` — a `Draft` Plan never permits the move
- source file exists
- destination path does not exist
- the archive directory exists

After running the move, verify all of the following:
- destination exists
- source no longer exists
- the move is recorded as a Git rename or staged move

- **If the file cannot be moved, report `Blocked` for that file: terminal for that file, no
  automatic retry.** In a Multi-file-processing batch only that file's cycle halts (its output
  document stays generated but unarchived) and the batch continues strictly sequentially, not in
  parallel (`rules/ai-execution.md` Global Safety Restrictions (Base)); Completion Criteria
  (below) tracks completion per file.
- Only after confirming the move succeeded, consider the cycle complete.

## Completion Criteria

The cycle is complete only when:
- output document generated and validated
- source file moved to archive and verified
- no unresolved blocking items remain

These criteria apply per file, per `Sequential Target Processing (Base)`'s per-file gating —
a batch containing one `Blocked` file alongside otherwise-`Completed` files is a valid,
partially-complete outcome, not a batch-wide failure.

## Traceability Template

Each workflow must include a Traceability section using the canonical template from `templates/traceability.md` with workflow-specific field values.