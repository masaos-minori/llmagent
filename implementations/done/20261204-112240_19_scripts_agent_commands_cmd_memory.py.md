## Goal

Migrate the memory command emission to the client and remove its silent skip.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 19): Modify: `_emit_memory_audit()` emits through the client and no longer skips on an unavailable service.

## Assumptions

- The skip at lines 54-56 is the state the Plan replaces.

## Design decisions

- One entry point per process: a command module builds no record and chooses no failure behavior.

## Alternatives considered

N/A: keeping the skip would leave a silent success path.

## Implementation
### Target file
`scripts/agent/commands/cmd_memory.py`

### Procedure
Emit through the client at `_emit_memory_audit()`; the unavailable state replaces the skip at line 56.

### Method
Resolve the client through the service slot; report the failure state to the caller.

### Details
Lightweight row: one function, no persistence or security impact beyond the fail-closed rule.

### Companion test files
- `tests/agent/commands/test_memory_consistency.py`
  - Procedure: Assert memory emission through the client, no silent skip.
  - Validation: `uv run pytest tests/agent/commands/test_memory_consistency.py -q`.

## Compatibility considerations

Command module, no cross-layer importer.

## Security considerations

Fail-closed: a skipped emission must not read as success.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/commands/test_memory_consistency.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The command emits only through the client and the skip is gone.

## Out of Scope

The `assert` statement at line 142 flagged by bandit `B101`, which is pre-existing and not this row's scope.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/commands/cmd_memory.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/commands/test_memory_consistency.py: 30 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-005 (one record shape)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/commands/cmd_memory.py`, `tests/agent/commands/test_memory_consistency.py`
