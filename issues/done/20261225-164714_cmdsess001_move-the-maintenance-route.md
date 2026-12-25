# Move the maintenance route table out of _cmd_session

## Priority
Low

## Summary
Build the `/session` maintenance route table in its own method and drop three one-line RAG wrappers, so that `_cmd_session` only dispatches.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/commands/`. `issues/done/20261224-205522_r2cmd001_commands-code-quality.md` listed `_cmd_session` as over 80 lines; it is still over that limit.

## Problem
In `scripts/agent/commands/cmd_session.py`:
- `_SessionMixin._cmd_session` is 93 lines without its docstring (AST `end_lineno` count), more than half of it the inline `routes` dict literal.
- `_rag_rebuild_fts`, `_rag_prune_vec`, and `_rag_recover` each forward one call to `RagMaintenanceService` and are referenced only by that dict (`rg '_rag_rebuild_fts|_rag_prune_vec|_rag_recover' scripts tests docs tools`).
- The comment `The table is built per call because checkpoint and recover read the tail.` appears twice.

## Reason for Change
Argument parsing, subcommand dispatch, and job routing are mixed in one method.

## Implementation Intent
Extract one private method that returns the route table for a given argument tail. The RAG routes construct `RagMaintenanceService` inside their own job callable.

## Target Files or Areas
- `scripts/agent/commands/cmd_session.py`

## Required Changes
- Add a private method that takes the argument tail and returns the route table; `_cmd_session` calls it.
- Replace the three RAG wrapper methods with direct `RagMaintenanceService` calls in the routes, keeping the operator note about stopping `rag-pipeline-mcp` and ingestion on the `rag-recover` route.
- Remove the duplicated comment line.

## Constraints
- No behavior change: subcommand names, `StoreTarget`, operation names, the `memory-rebuild-fts` argument rejection, and error types stay as they are.
- `_rag_consistency` and `_db_session_stats` stay: they format output.
- Each RAG service instance is still created inside the job callable, not when the table is built.

## Acceptance Criteria
- `_cmd_session` is under 80 lines.
- The three wrapper names no longer exist.
- `tests/agent/commands` passes without changing assertions. `test_command_def_sync.py` `_handler_source` must also read the route table method, because it searches the handler source for subcommand literals.

## Testing Expectations
`uv run pytest tests/agent/commands`, ruff, mypy, lint-imports.

## Documentation Impact
Update the `_SessionMixin` module docstring only if it names a changed method. Regenerate reference tables if `tools/generate_reference_table.py --check` reports drift.

## Out of Scope
- Changing `/session` subcommands or their output.
- `_parse_export_args` and `/jobs` handling.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Move the table as is; do not redesign routing.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164714
- **Related target files**: `scripts/agent/commands/cmd_session.py`
