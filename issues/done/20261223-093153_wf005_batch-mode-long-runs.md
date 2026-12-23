# Formalize batch execution mode and background runs for long full gates

## Priority
Low

## Summary
`rules/toolchain.md` prescribes the validation sequence after each implementation
step, but a multi-procedure batch ran targeted tests plus fast gates per procedure
and one full run plus `diff-cover` at the end of the batch by user agreement.
Document that batch mode as an explicit opt-in option, require the procedure's
Execution Status to record the chosen mode, and add an operational note for running
full gates in the background when they exceed the foreground timeout.

## Background
Operationally observed on 20261223 during batch `20261222-200149`:
- The first foreground `uv run python tools/run_validation_gates.py --full` run
  exceeded the 600-second foreground timeout and was terminated (exit 143); the
  background re-run completed with all gates Pass.
- The batch executed targeted tests plus fast gates per procedure and a single
  full run plus `diff-cover` at the end, by prior agreement with the user. This
  deviates from `rules/toolchain.md`'s "Run this order after each implementation
  step" and was recorded only in per-procedure Execution Status notes.
- `rules/toolchain.md` states the full-suite time is host-dependent (about 260 s
  filtered on a 4-thread host), which is below typical foreground timeouts but
  was not met on this host during this run.

Verification (2026-12-23, adversarial pass):
- Plan batch mode already exists: `skills/code-implementation/workflow-edge.md` "Batch mode (plan
  batch)" states targeted tests per member, one full suite plus diff-cover at the end, row 3 kept
  `In Progress` until that run passes, and Resume; `workflow.md` "Multi-file processing" calls them
  the stated exceptions. It applies whenever a run holds two or more procedures of one Plan, so it
  is not an opt-in option, and the Execution Status already records it (row 3 `In Progress`).
- `rg -n "260 s|about 260|foreground|background" rules/toolchain.md` has no hit: the "about 260 s"
  figure of this issue is not in the document.
- The only gap is a note for a full run that exceeds the caller's foreground timeout.

## Problem
Batch execution is legitimate but undocumented, so it depends on an ad-hoc
agreement that is invisible to the next session; and full runs that exceed the
foreground timeout are killed rather than backgrounded, costing a rerun.

## Reason for Change
The policy document should describe the mode that is actually used, so the
toolchain rule and batch practice stop drifting. The background rerun cost was
already paid in this session.

## Implementation Intent
Decided 2026-12-23: plan only the remaining difference. `rules/toolchain.md` gains (1) one sentence
that the sequence after each step has the plan batch exception of `skills/code-implementation/workflow-edge.md`
and (2) a note to start a full run in the background from the start when it can exceed the caller's
foreground timeout. No tool, template, or code-implementation change.

## Target Files or Areas
- `rules/toolchain.md` (the standard validation sequence and the full-suite section)

## Required Changes
- Pointer sentence from the standard validation sequence to the plan batch exception.
- Background-run note for full gates; no timing figure that is not measured.

## Constraints
- `tools/run_validation_gates.py` behavior is not modified; this is policy
  documentation only.
- The existing per-step sequence stays the default; batch mode does not weaken any
  gate.

## Acceptance Criteria
- `rules/toolchain.md` points to the plan batch exception and holds the background-run note.
- The per-step sequence stays the default; no gate behavior changes.

## Testing Expectations
Not required: policy-documentation-only change with no behavior change; verified by
documentation review against this issue's Background facts.

## Documentation Impact
Rules and skill-workflow documentation only (`rules/toolchain.md`,
`skills/code-implementation/`, template field note); no `docs/*.md` domain doc
change is required.

## Out of Scope
- A new batch mode, an Execution Status mode field, and template changes.
- Gate selection, `diff-cover` thresholds, coverage behavior, and automating background execution.
- Rewriting archived Execution Status tables of batch `20261222-200149`.

## Dependencies
- No open issue covers this problem; the Phase 4 sibling check found no overlap.
- Related to `issues/20261223-093124_wf004_plan-row-mapping-order.md` only in that
  both make batch state visible; no order required.

## Unresolved Questions
N/A: opt-in versus default is moot (plan batch is already conditional on the run content); decided on 2026-12-23 to plan only the remaining difference.

## AI Implementation Instruction
Documentation-only change; keep the default per-step sequence intact. Add the
opt-in wording verbatim as a policy option, not as enforcement. Do not modify any
tool. Record the mode decision in the procedure's Execution Status, not elsewhere.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-093153
- **Related target files**: rules/toolchain.md, skills/code-implementation/workflow.md, templates/implementation-procedure.md
