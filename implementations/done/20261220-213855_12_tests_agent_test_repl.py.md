## Goal

Update the fixture assignments so the removed mapping is no longer set as state (REQ-006, AC-004; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 12 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this test file, two fixture assignments.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: fixture assignment `:81`; `TestPersistSessionDiagnostics` at `:681` with the assignment at `:692` carrying a `"compress"` key the display cannot print and belonging to persistence, not output (checked in Step 3).
- Persistence assertions in this file read stored content, not the mapping, so they stay green after the assignment is dropped; the pins in `tests/agent/test_session_persister.py` are row 10.

## Design decisions

- Deletion on the recorded branch; on the producer branch the assignment would set a recorded sample instead.

## Alternatives considered

- Keeping the assignment as fixture noise: rejected; it assigns an attribute the recommended branch removes.

## Implementation
### Target file
`tests/agent/test_repl.py`

### Procedure

Remove the mapping assignments at `:81` and `:692`. No other fixture line or assertion changes.

### Method

Fixture cleanup in the same commit as the field removal (row 1).

### Details

- The `"compress"` key question resolves with the removal; no key-domain statement remains (REQ-003).

## Compatibility considerations

- No other file reads these fixtures.

## Security considerations

- N/A: fixture cleanup.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Persistence tests | `uv run pytest tests/agent/test_repl.py` | Green after the fixture change |

## Completion criteria

- No fixture in this file sets the removed mapping (REQ-006, AC-004).

## Out of Scope

- The state field removal (row 1); the persisted pins (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Remove the fixture assignments at `:81` and `:692` per Procedure (REQ-006) | Completed | 2026-12-20 | 2026-12-21 | Pins verified at HEAD `7dd780828`; both assignments removed in the same commit as the state field (row 1). The `:692` case in `TestPersistSessionDiagnostics` (`:681`) loses the `"compress"` key the display cannot print |
| 9 | Run the validation sequence (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/agent/test_repl.py` green |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `tests/agent/test_repl.py`
