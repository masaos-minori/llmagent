# Consolidate restated pipeline rules and settle the close-command paths

## Priority
Low

## Summary
A few rules are restated in paraphrase across the three pipeline workflows and the shared rules, and the Step 7 close of `code-implementation` offers several command paths. Keep one canonical statement per rule, point to it from each workflow, and name one primary close path, without removing any local safety or completion gate.

## Background
- The `check_evidence_freshness.py` exit-code handling (exit 0 means do not re-verify, exit 1 means re-verify only the listed files, exit 2 or a tool failure means verify all) is written out in `skills/plan-to-implementation-procedure/workflow.md` Step 3a and `skills/code-implementation/workflow.md` Step 3a. `rules/ai-execution.md` "Adversarial Verification (Base)" states only the unchanged-claims part (Explicit in docs).
- The archival move rule ("`git mv` only; no `mv`, `cp` plus `rm`, or file-copy API; report `Blocked` on failure") is restated in `skills/issue-to-plan/workflow.md` Step 10, `skills/code-implementation/workflow.md` Step 7, and `rules/workflow-lifecycle.md` "Archival Move" (Explicit in docs).
- `skills/code-implementation/workflow.md` Step 7 offers `close-implementation`, `close_procedures_batch.py`, and a direct `git mv`; `workflow-edge.md` adds `build_batch_close_records.py` with `set_step_status_batch.py` for a batch (Explicit in docs).
- `skills/*/quickref.md` repeats commands that `workflow.md` owns and says `workflow.md` wins on a difference. `tools/check_skills_references.py` checks that a tool path named in a card exists (`card-unknown-tool`) but no tool compares a card's commands with the workflow's (Explicit in code); whether such a check is wanted is 不明.
- A lexical scan on 2026-12-19 found no verbatim duplication of normative sentences in these files, so the remaining overlap is paraphrase and is small (Operationally observed).
- Source: pipeline review of 2026-12-19 in the session chat.

## Problem
Paraphrased restatements can drift: a change to the exit-code handling or to the move rule must be made in several places, and several close paths leave an executor to choose among tools. The cost is small per cycle and grows with each edit.

## Reason for Change
Nothing fails today, and the saving is a few hundred bytes per workflow. It is Low because it is a non-blocking consistency improvement.

## Implementation Intent
For each restated rule, make the shared file the single canonical statement (extending `rules/ai-execution.md` Adversarial Verification with the full exit-code handling, and keeping `rules/workflow-lifecycle.md` Archival Move as the move rule), then reduce the workflow text to a one-line reference plus any local condition. Keep every local safety or completion gate that must stay independently readable. State one primary close path for Step 7 and mention the others only as stated exceptions.

## Target Files or Areas
- `rules/ai-execution.md`
- `rules/workflow-lifecycle.md`
- `skills/plan-to-implementation-procedure/workflow.md`
- `skills/code-implementation/workflow.md`
- `skills/code-implementation/workflow-edge.md`
- `skills/issue-to-plan/workflow.md`

## Required Changes
- Move the exit-code handling into `rules/ai-execution.md` Adversarial Verification and replace the two workflow copies with references.
- Replace the move restatements in the two workflows with a reference to `rules/workflow-lifecycle.md` Archival Move plus the phase's own command.
- Decide the primary Step 7 close path and rewrite the Step 7 paragraph so each other path is a named exception.
- Record the owner's answer on whether a card-versus-workflow drift check is wanted; do not add a tool in this issue.

## Constraints
- Preserve every requirement, prohibition, condition, and exception when moving a rule; a local gate that a step needs on its own stays.
- Use the reference form `See <file>, section "<heading>"`.
- Do not create a mandatory-load cycle between the files; `tools/check_skills_heading_cycles.py` must stay clean.
- Keep each file within its recorded size ceiling.

## Acceptance Criteria
- Each restated rule has one canonical statement and every other occurrence is a reference.
- Step 7 names one primary close path and states when another path applies.
- No normative meaning is lost: each moved sentence is traceable in the canonical file.
- `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/check_skill_size.py`, and `tools/run_validation_gates.py` report no failure.

## Testing Expectations
Not required: instruction text only. Run the checkers above.

## Documentation Impact
Yes, limited to the files listed.

## Out of Scope
- Adding a card-drift checker (a tool change needs its own issue if the owner wants it).
- The pointer and Step 0 changes in `issues/20261219-180134_wfopt001_pointer-lookups.md` and `issues/20261219-180135_wfopt002_step0-load-scope.md`.
- Changes to any tool's behavior.

## Dependencies
- Related to `issues/20261219-180136_wfopt003_ambiguous-instructions.md`, `issues/20261219-180134_wfopt001_pointer-lookups.md`, and `issues/20261219-180135_wfopt002_step0-load-scope.md`: all edit the same workflows. Do this one last and re-verify citations.

## Unresolved Questions
- Which close path does the owner want as primary for a single procedure and for a batch? (不明.)
- Is a card-versus-workflow drift check wanted? (不明.)

## AI Implementation Instruction
Move one rule at a time and re-read the canonical text after each move. Stop and report if a workflow's local gate would become unreadable without the moved text.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180138
- **Related target files**: `rules/ai-execution.md`, `rules/workflow-lifecycle.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-edge.md`, `skills/issue-to-plan/workflow.md`
