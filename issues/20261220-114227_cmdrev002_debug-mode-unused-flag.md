# Resolve the debug-mode flag that no pipeline step reads

## Priority
Medium

## Summary
`/debug` toggles a flag that the command documentation says controls RAG pipeline step output, but the
only code that reads the flag is the `/stats` display of the flag itself. Decide whether a pipeline step
must honor it or whether the flag and its display field should be removed, and align the documentation,
the command, and the tests with the answer.

## Background
- `scripts/agent/context.py:111` declares `debug_mode: bool = False` on the conversation state. (Explicit
  in code)
- `scripts/agent/commands/cmd_debug.py:68-77` is the only writer: it flips the flag and prints ON or OFF.
  The branch comment says the no-subcommand form toggles "RAG pipeline step debug output". (Explicit in
  code)
- The only readers in `scripts/` are `scripts/agent/commands/cmd_config_stats.py:97`, which copies the
  flag into `StatsViewModel` (`scripts/agent/commands/models.py:38`), and `:143`, which prints it. No
  pipeline, retrieval, or workflow code reads it. (Confirmed by repository evidence)
- `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` states that `/debug`
  "Toggles debug mode, which controls RAG pipeline step output, and reports ON or OFF". The documented
  effect has no implementation. (Explicit in code for the documentation claim)
- Tests assert the flag value only: `tests/agent/commands/test_cmd_debug.py:66,90,97`, and several command
  test modules set it as fixture state (`tests/agent/commands/test_agent_cmd_context.py:36`,
  `tests/agent/commands/test_agent_cmd_config.py:49`, `tests/agent/commands/test_cmd_config_char.py:64`).
  No test asserts a behavioral effect of the flag. (Confirmed by repository evidence)
- `scripts/agent/commands/cmd_debug.py` is 3608 B and `scripts/agent/commands/models.py` is 1046 B with
  one production importer; `ADR-019` records `models.py` as a gated candidate, so this issue proposes no
  merge.

## Problem
The flag is a write-only state: its documented purpose is to change output somewhere, and no code
consults it. The command therefore reports a state that has no effect, and the documentation describes a
control an operator can use with no result. Because the flag is displayed by `/stats`, the state also
looks like a measured pipeline setting rather than an unused field.

## Reason for Change
The documented behavior is the last trace of a pipeline stage that no longer consults debug state, so
the flag survives as a surface without an owner. Either the pipeline should honor the flag, in which case
the behavior must be implemented, or the flag should be removed with its display field, so the command
stops reporting a control that does nothing. Both answers change what `/debug` means, so the decision has
to be recorded before code changes.

## Implementation Intent
Record the decision first. If the flag is intended to gate pipeline step output, name the step that reads
it and implement the read through the existing state, not through a new mechanism; log-level control
already exists through `/debug verbose` and must stay separate from the flag. If the flag is not intended
to have a consumer, remove it from the conversation state, remove the `/stats` row and the view-model
field that render it, and make `/debug` report only what it can actually do, which is log level. Update
the documentation row to the chosen meaning.

## Target Files or Areas
- `scripts/agent/context.py` (`:111` the flag)
- `scripts/agent/commands/cmd_debug.py` (`:68-77` the toggle branch)
- `scripts/agent/commands/cmd_config_stats.py` (`:97`, `:143` the reader and the display row)
- `scripts/agent/commands/models.py` (`:38` the view-model field)
- `tests/agent/commands/test_cmd_debug.py:66,90,97` and the command test fixtures that set the flag
- `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40`

## Required Changes
- Record whether a pipeline step must honor the flag.
- In the consumer case: add the read at the step the documentation names and a test that shows output
  changes when the flag is on.
- In the removal case: remove the flag from the conversation state, the `/stats` row, and the view-model
  field, and change `/debug` to report log level only.
- Update the documentation row to the chosen meaning, and update the tests that assert the flag value.

## Constraints
- Log-level control through `/debug verbose` and `/debug normal` must not change; it is a separate
  mechanism from the flag.
- The aggregate-only rule in the verbose block stays unchanged (see the placeholder-row issue in the same
  batch).
- `/stats` rows that print measured counters must not change; only the row that renders the flag is in
  scope.
- `scripts/agent/commands/models.py` is an `ADR-019` candidate already recorded in the ADR, gated on
  per-candidate owner approval; this issue does not merge it.
- Removing the flag changes an operator-visible command behavior, so the change must be stated in the
  commit message.

## Acceptance Criteria
- Either a pipeline step reads the flag and its behavior changes with it, verified by a test, or the flag,
  its display row, and its view-model field no longer exist.
- `/debug` reports only behavior the command actually performs.
- The documentation row matches the implemented behavior.
- `uv run pytest tests/agent/commands/` and the documentation gates pass.

## Testing Expectations
- Update `tests/agent/commands/test_cmd_debug.py:66,90,97` with the decision; in the consumer case add an
  assertion on the output change, in the removal case remove the flag assertions.
- Update the command test fixtures that set the flag (`test_agent_cmd_context.py:36`,
  `test_agent_cmd_config.py:49`, `test_cmd_config_char.py:64`) only if the flag is removed.
- Documentation consistency check for the commands domain (`tools/check_docs_consistency.py`).

## Documentation Impact
`docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` must state what `/debug`
controls after the decision. Keep it at behavior level: what the operator sees and what changes. Do not
describe the display row as a pipeline setting if the flag has no consumer.

## Out of Scope
- The four literal reason rows in the verbose branch, tracked in a separate issue of this batch.
- Log-level behavior of `/debug verbose` and `/debug normal`.
- Any merge in the commands package under `ADR-019`.
- The `/stats` help text and docstring claims, tracked in a separate issue.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the merge policy; this
  issue requests no merge.
- `issues/20261220-114226_cmdrev001_debug-placeholder-reason-rows.md` shares the same command file, so the
  two changes must not be planned independently on the verbose branch.

## Unresolved Questions
- Which pipeline step the documentation means by "RAG pipeline step output". No code in `scripts/rag/` or
  `scripts/agent/` reads the flag, so the step is not identifiable from the repository. (Needs
  confirmation; it decides whether the flag has a consumer)

## AI Implementation Instruction
Do not remove the flag before the decision is recorded. Do not add a new debug mechanism or a new state
field. Change only the flag, its display row, the view-model field, the toggle branch, and the tests that
assert it, plus the documentation row. Run the commands test suite, `uv run lint-imports`, and the
documentation gates.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114227
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/commands/cmd_debug.py`,
  `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/models.py`,
  `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_cmd_context.py`,
  `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`,
  `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`
