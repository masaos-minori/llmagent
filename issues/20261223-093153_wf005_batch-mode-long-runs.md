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

## Problem
Batch execution is legitimate but undocumented, so it depends on an ad-hoc
agreement that is invisible to the next session; and full runs that exceed the
foreground timeout are killed rather than backgrounded, costing a rerun.

## Reason for Change
The policy document should describe the mode that is actually used, so the
toolchain rule and batch practice stop drifting. The background rerun cost was
already paid in this session.

## Implementation Intent
Add to `rules/toolchain.md`: an opt-in batch mode (targeted gates per procedure,
one full run plus `diff-cover` at the end of the batch), a requirement that the
procedure Execution Status records which mode was used, and an operational note
that a full run exceeding the foreground timeout must be started as a background
run from the start. No gate selection, coverage, or threshold behavior changes.

## Target Files or Areas
- `rules/toolchain.md`
- `skills/code-implementation/workflow.md` (per-procedure steps, Execution Status)
- `templates/implementation-procedure.md` (Execution Status field note)

## Required Changes
- Batch mode clause in the toolchain, marked opt-in per batch.
- Execution Status records the mode choice (targeted-only per procedure plus the
  batch-end full run).
- Background-run note for full gates exceeding the foreground timeout.

## Constraints
- `tools/run_validation_gates.py` behavior is not modified; this is policy
  documentation only.
- The existing per-step sequence stays the default; batch mode does not weaken any
  gate.

## Acceptance Criteria
- `rules/toolchain.md` states batch mode, its opt-in condition, and the Execution
  Status recording requirement.
- A procedure template or workflow step names the mode field explicitly.
- The background-run note exists and matches the observed timeout behavior.

## Testing Expectations
Not required: policy-documentation-only change with no behavior change; verified by
documentation review against this issue's Background facts.

## Documentation Impact
Rules and skill-workflow documentation only (`rules/toolchain.md`,
`skills/code-implementation/`, template field note); no `docs/*.md` domain doc
change is required.

## Out of Scope
- Changing gate selection, `diff-cover` thresholds, or coverage behavior.
- Automating background execution inside the gate tool.
- Retroactively rewriting archived Execution Status tables for batch
  `20261222-200149`.

## Dependencies
- No open issue covers this problem; the Phase 4 sibling check found no overlap.
- Related to `issues/20261223-093124_wf004_plan-row-mapping-order.md` only in that
  both make batch state visible; no order required.

## Unresolved Questions
- Whether batch mode should become the default for multi-procedure batches or stay
  opt-in per batch — `Needs confirmation`, recommended opt-in (this batch's mode
  came from an explicit user agreement).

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
