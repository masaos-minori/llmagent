# Add an operator path for rag.sqlite recovery

## Priority
Medium

## Summary
rag.sqlite recovery exists only as a Python function; no command or CLI reaches it.

## Background
- `db_07_api_and_operations-recovery-and-reference.md` documents the Python call as the only procedure.

Adversarial verification (2026-12-24):
- Confirmed: `recover_corruption()` is reached only by `DbMaintenanceService` (session) and `RagMaintenanceService.recover()`, which has no caller.
- `/session recover` routes to the session store only. The `recover` job profile already requires confirmation, and `StoreTarget.RAG` routes exist for consistency, rebuild, and prune.
- `RagMaintenanceService.recover()` has no stop handling and no post-check, unlike `recover_session()`.
- `rag-pipeline-mcp` and ingestion open `rag.sqlite`; no exclusive-access mechanism exists, so the operator must stop them first.

## Problem
An operator cannot recover a corrupt rag.sqlite without writing Python.

## Reason for Change
The documentation audit of 2026-12-24 found this gap; it needs an owner decision or a new feature, so it was not fixed with the other findings.

## Implementation Intent
Add a `rag` target to `/session recover`, or a small CLI, that calls the existing recovery function.

## Target Files or Areas
- `scripts/agent/commands/cmd_session.py`
- `scripts/agent/commands/command_defs_list.py`
- `scripts/agent/services/rag_maintenance_service.py`
- `tests/agent/services/test_rag_maintenance_persistence.py`
- `tests/agent/commands/test_agent_cmd_session.py`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
- `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

## Required Changes
- Add `/session rag-recover [backup_path]` with confirmation, cooperative stop, and a post-check.
- Document that `rag-pipeline-mcp` and ingestion must be stopped first.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- An operator can run rag recovery without writing Python.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update db_07.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none. Decision: add `/session rag-recover [backup_path]`, matching the other `rag-*` subcommands; `/session recover` keeps its meaning.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095522
- **Related target files**: `scripts/db/recovery.py`, `scripts/agent/commands/cmd_session.py`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
