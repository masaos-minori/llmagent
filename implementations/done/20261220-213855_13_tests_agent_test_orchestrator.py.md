## Goal

Update the fixture assignment so the removed mapping is no longer set as state (REQ-006, AC-004; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 13 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this test file, one fixture assignment at `:154`.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: fixture assignment `:154` sets the mapping as state only; no assertion in this file names the mapping (checked in Step 3).
- The ADR-cited cases in this file (`TestSingleLlmTurnExecutorOwnership`, `TestNoServerSideSafetyReimplementation`, `TestWorkflowLoadFailureIsFatal` in `docs/10_adr/adr_01_index.md:192,250,251`) do not read the mapping and stay green.

## Design decisions

- Deletion on the recorded branch; no assertion changes.

## Alternatives considered

- Keeping the assignment as fixture noise: rejected; it assigns an attribute the recommended branch removes.

## Implementation
### Target file
`tests/agent/test_orchestrator.py`

### Procedure

Remove the mapping assignment at `:154`. No other fixture line or assertion changes.

### Method

Fixture cleanup in the same commit as the field removal (row 1).

### Details

- Existing tests stay green.

## Compatibility considerations

- No other file reads this fixture.

## Security considerations

- N/A: fixture cleanup.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Existing tests | `uv run pytest tests/agent/test_orchestrator.py` | Green after the fixture change |

## Completion criteria

- No fixture in this file sets the removed mapping (REQ-006, AC-004).

## Out of Scope

- The state field removal (row 1); the ADR-cited cases read by the ADR reference gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Remove the fixture assignment at `:154` per Procedure (REQ-006) | Completed | 2026-12-20 | 2026-12-21 | Pin verified at HEAD `7dd780828`; assignment removed in the same commit as the state field (row 1) |
| 9 | Run the validation sequence (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/agent/test_orchestrator.py` green |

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
- **Related target files**: `tests/agent/test_orchestrator.py`
