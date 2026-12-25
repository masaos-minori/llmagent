## Goal
- Make `_cmd_session` only parse and dispatch: the maintenance route table moves to its own method and three one-line RAG wrappers are removed.

## Priority
Low

## Scope
- **In-Scope**: The route table extraction and the RAG wrapper removal.
- **Out-of-Scope**: Subcommands, output, `_parse_export_args`, `/jobs`.
- **Dependencies**: N/A: none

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
Add `_maintenance_routes(rest)` returning the table. Each RAG route lambda constructs `RagMaintenanceService` and calls it.

## Requirements
- `REQ-001`: `_cmd_session` obtains the route table from a private method and is under 80 lines.
- `REQ-002`: The RAG routes call `RagMaintenanceService` directly inside the job callable; the three wrapper methods are removed.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify `_cmd_session` and add `_maintenance_routes`; remove the three RAG wrappers. | The route table and wrappers inflate the dispatcher. | `REQ-001`, `REQ-002` | `scripts/agent/commands/cmd_session.py` `_cmd_session` routes dict and `_rag_rebuild_fts` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/commands/test_command_def_sync.py` | Modify `_handler_source` to read the route table method too. | It searches `_cmd_session` source for subcommand literals. | `REQ-002` | `test_every_registered_subcommand_is_handled_by_its_handler` failed after the move (found during implementation) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_agent_cmd_session.py` | Existing route behavior assertions | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `_cmd_session` is under 80 lines without its docstring.
- `AC-2` (`REQ-002`): No `_rag_rebuild_fts`, `_rag_prune_vec`, or `_rag_recover` remains and `tests/agent/commands` passes with no assertion changed.

## Tests
`uv run pytest tests/agent/commands` with assertions unchanged (`REQ-001`, `REQ-002`); the design adds no branch.

## Documentation Impact
N/A: private structure only; no `docs/*.md` names the removed methods.

## Assumptions
- Route callables stay synchronous and receive the job's stop event.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_command_def_sync.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A. Add `_maintenance_routes(rest)` returning the table. Each RAG route lambda constructs `RagMaintenanceService` and calls it. No module boundary, schema, or configuration changes.

## Implementation steps
1. **Phase 1: Move the route table and remove the RAG wrappers**
   - [ ] Add `_maintenance_routes` and move the routes table into it, keeping one copy of the per-call comment (`REQ-001`; `scripts/agent/commands/cmd_session.py`)
   - [ ] Replace the three wrapper methods with direct `RagMaintenanceService` calls in the routes (`REQ-002`; `scripts/agent/commands/cmd_session.py`)
   - [ ] Update the handler-source helper (`REQ-002`; `tests/agent/commands/test_command_def_sync.py`)
   - [ ] Run `uv run pytest tests/agent/commands` (`REQ-002`; `scripts/agent/commands/cmd_session.py`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Unit | `uv run pytest tests/agent/commands` | All pass | Pass; `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: A route lambda drops the stop event or the operator note about stopping `rag-pipeline-mcp`. → **Mitigation**: Keep `stop=stop` on each call and keep the note as a comment on the `rag-recover` route.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the route table and remove the RAG wrappers | Completed | — | 20261225-180532 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-175918_01_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175918_02_tests_agent_commands_test_command_def_sync.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164714_cmdsess001_move-the-maintenance-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-175717
- **Evidence revision**: aba1018d777e735984d4246f5cefd4701e4001a9
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_command_def_sync.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 | `scripts/agent/commands/cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Required Changes 2 | `scripts/agent/commands/cmd_session.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Required Changes 2 | `tests/agent/commands/test_command_def_sync.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-175918 -->
