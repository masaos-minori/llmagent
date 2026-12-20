# Remove the parse-error field and the unconsumed declared surface in the command utilities

## Priority
Medium

## Summary
`ParsedArgs` carries an `error` field that the parser never sets and no code reads, while the command layer
reports parse failures by raising `CommandValidationError`. The module also declares a public surface that
no consumer uses. Remove the field, decide whether the declared surface is a contract, and record the
module's `ADR-019` status without proposing a merge.

## Background
- `scripts/agent/commands/utils.py:23-31` defines `ParsedArgs` with `error: str | None = None  # None =
  parse success`. (Explicit in code)
- `parse_command_args` (`:34-56`) never assigns `error`; it only fills `subcommand`, `positional`, and
  `flags`. (Explicit in code)
- No code reads this field. Every `result.error` occurrence in `scripts/` belongs to a different result
  type (`scripts/agent/startup_component_init.py:142-143`, `scripts/agent/mcp_call_recovery.py:203`,
  `scripts/agent/services/mcp_health.py:512-517`, `scripts/agent/memory/ingestion.py:240`), and no test
  reads `ParsedArgs.error`. (Confirmed by repository evidence)
- The command layer reports usage errors by raising: `parse_int_arg` raises `CommandValidationError`
  (`scripts/agent/commands/utils.py:63-88`), and `scripts/agent/commands/registry.py:145-159` renders
  `CommandValidationError`, `CommandParseError`, and `CommandDispatchError` as `[usage]`. So the field's
  documented mechanism is not the mechanism the package uses. (Explicit in code)
- `scripts/agent/commands/utils.py:16-20` declares `__all__` with three names. No code imports the module
  with a star import, and no tool reads `__all__` (`grep` over `tools/` returns no match). The API manifest
  (`registry/manifests/agent_api.yaml:136-143`) and the generated reference row
  (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:57-58`) record the names by file path,
  not by the declared surface. (Confirmed by repository evidence)
- `ADR-019` candidate rule: `scripts/agent/commands/utils.py` is 2711 B, above the 2 KB limit, so it is
  outside the candidate rule. Graph count at HEAD `65db5dd16` (`tools/scan_import_graph.py`): fan-in 3
  (`cmd_context.py`, `cmd_session.py`, `db_session_ops.py`), no cycle. (Confirmed by repository evidence)
- `skills/DESIGN.md` "MUST NOT treat dead code, unused code, stale migrations, or obsolete documentation as
  active behavior" is the rule this finding applies.

## Problem
The field states a contract the parser does not implement: a caller that checks `parsed.error` always sees
`None`, so a parse failure looks like a success, and the real error path is an exception the field does not
describe. The declared surface has the same shape in a smaller form: it names names that nothing imports
through the module, so the module presents a public API that no consumer uses, and the documentation record
of that API is generated from the definitions rather than from the declaration.

## Reason for Change
Both are carried-over surfaces with no consumer: the field is the shape of an older parse result that
returned errors instead of raising, and the declared surface is a path no caller takes. Keeping them means
the module's contract describes a mechanism that does not exist, which is what makes ownership of the
parse-error path ambiguous between the field and the exception.

## Implementation Intent
Remove the `error` field from `ParsedArgs`, since the command layer already has one usage-error mechanism
through `CommandValidationError`, and do not add a second one. For the declared surface, record whether it
is intended as the module's public contract; if it is not, remove `__all__`, and if it is, give it a
consumer. Do not change the parsing behavior, the raise path, or the `[usage]` rendering.

## Target Files or Areas
- `scripts/agent/commands/utils.py` (`:16-20` the declared surface, `:23-31` the dataclass, `:34-56` the
  parser)
- `scripts/agent/commands/registry.py:145-159` (the usage-error rendering, read only)
- `registry/manifests/agent_api.yaml:136-143` and
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md:57-58` (read only, must stay consistent)
- `tests/agent/commands/` coverage of argument parsing

## Required Changes
- Remove the `error` field, or record the consumer that requires it before keeping it.
- Record whether the declared surface is a contract; remove it in the non-contract case.
- Add a test that asserts a parse failure reaches the caller through the usage-error exception, so the
  returned-field form cannot return.
- Re-run the reference-table gate so the generated rows stay consistent with the module.

## Constraints
- Argument parsing behavior must not change: `subcommand`, `positional`, and `flags` are filled exactly as
  they are today.
- `parse_int_arg`'s raise path and the `[usage]` rendering in `registry.py` must not change; the field
  removal must not introduce a second error mechanism.
- A private name must not be part of a declared public surface, and a declared surface must not name names
  nothing imports.
- No merge is proposed: the module is above the `ADR-019` size limit and has three production importers, so
  it is outside the candidate rule.
- `uv run lint-imports` must stay at 10 kept contracts, 0 broken.

## Acceptance Criteria
- `ParsedArgs` has no field the parser never sets, or the field has a named consumer and a test that reads
  it.
- No unconsumed declared surface remains, or the contract decision is recorded with its consumer.
- A test locks the usage-error path as the parse-failure mechanism.
- `uv run pytest tests/agent/commands/`, `tools/check_docs_consistency.py`,
  `tools/generate_reference_table.py --check`, and `uv run lint-imports` pass.

## Testing Expectations
- Targeted: the argument-parsing tests in `tests/agent/commands/`, extended with the raise-path assertion.
- Regression: a test asserting `ParsedArgs` has no unconsumed field, following the retired-symbol scan
  pattern in `tests/tools/test_removed_memory_surface_scan.py`.
- Documentation consistency and reference-table gates for the commands domain.

## Documentation Impact
The generated reference table and the API manifest must stay consistent with the module after the removal;
they are derived artifacts and must be regenerated, not hand-edited. No behavior-level documentation change
is required, because the documented behavior (usage errors render as `[usage]`) is already correct.

## Out of Scope
- `CommandParseError`, which is a separate finding in this batch.
- Any change to the usage-error rendering in `registry.py`.
- Any merge in the commands package under `ADR-019`.
- The memory package's `__all__` surface, tracked in the memory batch.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule; this
  issue requests no merge.
- `registry/manifests/agent_api.yaml` and the generated reference table, which must be re-checked after the
  removal.

## Unresolved Questions
- Whether the declared surface is intended as the module's public contract. (Needs confirmation)
- Whether the `error` field was intended for a future parse result that returns rather than raises. Nothing
  in the repository states this. (Needs confirmation)

## AI Implementation Instruction
Do not add an error-returning path to the parser. Remove only the unconsumed field and, after the contract
decision, the declared surface. Add the raise-path test before removing the field. Run the commands tests,
the reference-table check, the documentation consistency check, and `uv run lint-imports`.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114230
- **Related target files**: `scripts/agent/commands/utils.py`, `scripts/agent/commands/registry.py`,
  `registry/manifests/agent_api.yaml`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `tests/agent/commands/`
