## Goal

Convert the `_cmd_undo()` call sites and the `undo_last_turn` patches in this test file to the async API with identical asserted behavior (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 5 of `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`. One file is modified: this test file. Not a companion — it is named in `Related Tests` of two Plan rows (rows 2 and 3), so companion condition 2 fails and this row gets its own document.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): twelve `cmd._cmd_undo()` call sites at `tests/agent/commands/test_agent_cmd_context.py:113,134,156,179,192,199,208,226,244,261,279,301` (`:279,301` added to the Plan row in this cycle); patches at `:241,258,276`; confirmed.
- Behavior locks (`assert_called_once`, rendered-output captures) stay byte-for-byte in assertions; only the call mechanism and mock type change (REQ-005).

## Design decisions

- Use `await` inside async test methods or `asyncio.run` at the existing sync test bodies, matching the file's current style per site; patches move to `AsyncMock` so the awaited call resolves (Plan Step 3).

## Alternatives considered

- N/A: test-only row.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_context.py`

### Procedure

Convert the twelve call sites (`:113,134,156,179,192,199,208,226,244,261,279,301`) to the async API (`await` / `asyncio.run`) and the three patches (`:241,258,276`) to `AsyncMock`; asserted behavior unchanged (REQ-005).

### Method

Mechanical conversion; run green before any new case is added (this file gets no new cases in this Plan).

### Details

- Registry-construction coverage for the `is_async=True` flag (AC-4) is exercised through these tests after row 3 lands.

## Compatibility considerations

- The DB-side `AgentSession.undo_last_turn` tests in other modules are untouched (REQ-005).

## Security considerations

- N/A: test-only row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Converted behavior locks | `uv run pytest tests/agent/commands/test_agent_cmd_context.py` | Pass with identical assertions (AC-3, AC-4) |
| Gates | `uv run python tools/run_validation_gates.py` | Pass on the changed file |

## Completion criteria

- All existing locks in this file pass after conversion with identical assertions (REQ-005, AC-3, AC-4).

## Out of Scope

- The handler conversion (row 2); the flag change (row 3); the new ambiguous case (row 4, companion of document 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 3 | Convert the call and patch sites per Procedure (REQ-005) | Pending | — | — | |
| 5 | Run the validation sequence including this document's gates (AC-6) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: `issues/20261221-012933_sessrev003_undo-ambiguous-path-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-104349_sessrev003_undo-ambiguous-path-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-151143
- **Related target files**: `tests/agent/commands/test_agent_cmd_context.py`
