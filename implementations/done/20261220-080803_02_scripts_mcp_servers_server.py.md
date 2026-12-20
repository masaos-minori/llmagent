## Goal

Retarget the falsy-`own_config_file` branch in `scripts/mcp_servers/server.py` to raise
`ConfigIsolationError` instead of `ConfigPermissionError`, with the message text unchanged
(REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/server.py` is modified by this document.

## Assumptions

- `ConfigIsolationError` exists after the row-1 document; this change lands with it (Plan Phase 1).
- The branch runs before the dedup bootstrap and before any socket is created; that ordering must
  not change (REQ-005, fail-closed Constraint).

## Design decisions

- Keep the function-local import inside the branch (the file's existing style at lines 354-358); do
  not move it to module level, to avoid importing the class on the warn-and-continue path.

## Alternatives considered

N/A: fixed by the Plan decision; no restructure of the bootstrap sequence is allowed.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
1. In the falsy branch, change the local import to `from shared.config_errors import ConfigIsolationError` (new import line in this branch).
2. Raise `ConfigIsolationError` with the exact existing message string ("Config Isolation:
   own_config_file is falsy — cannot start without config isolation").

### Method
Two-line retarget (import name and raised class); no control-flow change.

### Details

- The truthy path (`ConfigLoader().load` with `ConfigMissingError` → warn-and-continue) is untouched.

## Compatibility considerations

- `ConfigPermissionError` remains the class for `restrict_to()` violations; no other raise site is
  affected (Plan Design).

## Security considerations

- Fail-closed ordering preserved: the refusal still occurs before any socket or dedup bootstrap
  (REQ-005).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Tests (after rows 3-4 land): `uv run pytest tests/mcp_servers/test_mcp_server_base.py
  tests/mcp_servers/test_config_isolation_fail_closed.py`.
- Gates: `uv run python tools/run_validation_gates.py`; import contract `uv run lint-imports`
  (`mcp_servers` → `shared` is established, no new boundary).

## Completion criteria

- The falsy branch raises `ConfigIsolationError`; message identical; targeted tests pass; no socket
  is created before the raise.

## Out of Scope

- Dedup bootstrap behavior; control-plane token resolution.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the branch as described in Implementation > Procedure/Method/Details | Completed | — | — | Lands with row 1 Branch retargeted; message identical; function-local import kept; raise still precedes dedup bootstrap and socket creation (REQ-005). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test files | Completed | — | — | Run after rows 3-4 land Targeted pair: 39 passed; gates pass; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20205 passed/1 skipped; diff-cover 100% (20 lines, 0 missing). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (branch raises the naming class), `REQ-005` (fail-closed ordering preserved)
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-002308_mcpstartrev001_config-error-semantics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080803
- **Related target files**: `scripts/mcp_servers/server.py`
