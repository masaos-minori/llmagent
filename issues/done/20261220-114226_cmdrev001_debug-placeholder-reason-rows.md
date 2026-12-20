# Decide whether the four literal reason rows in /debug verbose should print at all

## Priority
Medium

## Summary
`/debug verbose` prints four reason rows whose values are fixed string literals, not measured
counters, and the labels it uses do not match the groups the command documentation names. The
documentation also treats these diagnostics as not yet implemented and points at an uncertainty record
that tracks a different question. Decide whether the rows are meant to be a placeholder contract or
should be removed, then align the command, the documentation, and the tests.

## Background
- `scripts/agent/commands/cmd_debug.py:56-61` prints one row per group with the literal value
  `"not tracked"` for `scope`, `duplicate`, `fallback`, and `budget`. The values are constants in the
  source, not read from any counter. (Explicit in code)
- The block runs unconditionally in the verbose branch: the snapshot lines at `:41-48` are skipped
  before the first turn, but the four rows still print (`:56-61`). (Explicit in code)
- The code's own comment (`:49-55`) states that a group with no aggregate source prints `"not tracked"`
  instead of an unmeasured zero, and that the fallback group lost its aggregate source when the memory
  service slot was removed. (Explicit in code)
- `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:41` describes
  `/debug verbose` as reporting "Repository Context source and section selection, exclusion, fallback,
  and budget diagnostics (not yet implemented, SHARED-003)". The group names there are source and
  section selection, exclusion, fallback, budget; the command prints selection, exclusion, and the
  labels `scope` and `duplicate`, and no group named source or section. (Explicit in code)
- `SHARED-003` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`) is open on the
  `session` `vec0` enablement condition and the memory-model scope of `INV-21`, not on these
  diagnostics, so the documentation's cross-reference does not name the decision that the rows depend
  on. (Confirmed by repository evidence)
- `tests/agent/commands/test_cmd_debug.py:174-256` locks the four rows: it asserts the four values are
  `"not tracked"`, that a value must not contain a zero, that the rows print before the first turn, and
  that no path, content string, or hash appears in the output. (Explicit in code)

## Problem
The rows report a fixed string for four groups, so the command output cannot change as the system
behaves, and two of the labels name groups the documentation does not list. Three descriptions of the
same command disagree: the documentation says the diagnostics are not implemented, the code prints rows
for them, and the tests lock the rows as stable output. An operator reading the documentation expects
source and section diagnostics and instead receives rows that report nothing, under labels that do not
appear in the documentation.

## Reason for Change
The placeholder behavior is what remains after the counter behind one group was removed. Keeping the
rows means the command keeps presenting constants as diagnostics, and the documentation keeps pointing
at an uncertainty record that does not track this question. The choice needs an owner decision because
removing the rows is an observable behavior change, and the tests treat the current output as the
contract.

## Implementation Intent
Record the decision first: either the four groups get an aggregate source that the command reads, or the
rows are removed and the command reports only the groups it can measure. In the removal case, update the
documentation row to state what `/debug verbose` reports today and remove the cross-reference to the
uncertainty record; in the implementation case, name the groups the documentation uses and add the
aggregate source for each. Keep the safety rule unchanged: the verbose block reads aggregate counters
through the read-only accessor and never prints content, path, or secret values.

## Target Files or Areas
- `scripts/agent/commands/cmd_debug.py` (`:30-62`, the verbose branch)
- `scripts/agent/repository_context.py` (`RepositoryContextSnapshot`, the read-only accessor the block
  already uses, read only)
- `tests/agent/commands/test_cmd_debug.py:174-256` (the locked output shape)
- `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40-42`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (`SHARED-003`, read only; the
  cross-reference is the part in question)

## Required Changes
- Record the decision on the four rows before changing code.
- In the removal case: delete the four literal rows and update the tests that lock them.
- In the implementation case: add the aggregate source for each group and use the group names the
  documentation states.
- Align the documentation row with the command's actual output, including the group labels.
- Confirm whether `SHARED-003` is the correct tracking item for this command; if it is not, cite the
  record that is, or state that no open item covers it.

## Constraints
- The aggregate-only rule stays: the verbose block must not read configuration, the database, or
  content, and must not print a path, content excerpt, or secret value (`REQ-004` as stated in the code
  comment and locked by `tests/agent/commands/test_cmd_debug.py:232-241`).
- Do not print an unmeasured zero for a group without an aggregate source; the current tests assert that
  a stable non-numeric form is used instead.
- The empty form for a group with entries (`"none"`, `tests/agent/commands/test_cmd_debug.py:216-227`)
  must stay distinguishable from the no-source form.
- `scripts/agent/commands/cmd_debug.py` is 3608 B, so it is outside `ADR-019`'s 2 KB candidate rule and
  no merge is proposed here.

## Acceptance Criteria
- The command prints either measured values for the groups it names, or it prints no row for a group it
  cannot measure.
- The documentation row, the code labels, and the tests use the same group names.
- The aggregate-only rule is still enforced by a test that passes content, a path, and a hash through the
  snapshot and asserts none of them appears in the output.
- `uv run pytest tests/agent/commands/test_cmd_debug.py` and the documentation gates pass.

## Testing Expectations
- Update `tests/agent/commands/test_cmd_debug.py:174-256` in the same change as the decision: the four
  literal assertions must change with the behavior.
- Keep the no-content assertion (`:232-241`) and the before-first-turn case.
- Documentation consistency check for the commands domain (`tools/check_docs_consistency.py`).

## Documentation Impact
`docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40-42` must state what
`/debug verbose` reports after the decision, at behavior level, with the group names the command uses.
The uncertainty cross-reference must point at the record that actually covers the open question, or be
removed. No implementation-reference duplication and no historical note.

## Out of Scope
- The `debug_mode` flag and what it controls, tracked in a separate issue of this batch.
- The `/stats` help text and docstring claims, tracked in a separate issue.
- Any merge in the commands package under `ADR-019`; `token_display.py`, `commands/models.py`, and
  `cmd_tooling.py` remain gated per candidate.
- The `vec0` enablement condition that `SHARED-003` keeps open.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs any merge decision
  in the commands package; this issue requests none.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `SHARED-003` for the
  cross-reference confirmation.

## Unresolved Questions
- Whether the four groups are intended to have aggregate sources. The code comment states that a scope
  count, a dedup count, the last budget evaluation result, and the retrieval counters are not recorded
  anywhere, so an implementation case needs a new source rather than a new read path. (Needs
  confirmation; owner decision required)
- Whether `SHARED-003` is the record that tracks this command's diagnostics. (Needs confirmation)

## AI Implementation Instruction
Do not remove the four rows before the decision is recorded. Do not introduce a new counter source as
part of this issue. Keep the aggregate-only rule and the read-only accessor. Change only `cmd_debug.py`,
its tests, and the command documentation row, and run the commands test module plus the documentation
gates.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114226
- **Related target files**: `scripts/agent/commands/cmd_debug.py`,
  `scripts/agent/repository_context.py`, `tests/agent/commands/test_cmd_debug.py`,
  `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`,
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
