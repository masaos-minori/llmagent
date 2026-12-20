## Goal

Remove the two name-level recording claims that no code can back and the fixture assignment that sets the removed mapping as state (REQ-005, REQ-006, AC-004; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 14 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this integration test file, the fixture assignment at `:67` and the two cases at `:318` and `:333`.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: fixture assignment `:67`; test_handle_turn_records_latency_on_success at `:318` asserting at `:330`, test_handle_turn_records_latency_on_error at `:333` asserting at `:342`; both assertions are `is not None` only and cannot detect a missing producer — the assertion gap that let the mapping survive without a producer (checked in Step 3).
- On the recommended branch the names claim recording no code performs, so the cases are removed, not left unbacked; on the producer branch they would be retargeted to assert a recorded sample.

## Design decisions

- Removal on the recorded branch per REQ-005 (name-level claims that no test can back are removed rather than left in place).

## Alternatives considered

- Strengthening the assertions instead of removing the names: rejected on the recorded branch; there is no producer to assert against.

## Implementation
### Target file
`tests/integration/test_orchestrator_integration.py`

### Procedure

Remove the mapping assignment at `:67` and the two cases at `:318-331` and `:333-343`. No other integration assertions change.

### Method

Unbacked name-level claims removed in the same commit as the field removal (row 1).

### Details

- The display pin moves to `tests/agent/commands/test_agent_cmd_config.py` (companion of row 3).

## Compatibility considerations

- No other file references these case names.

## Security considerations

- N/A: test removal.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Remaining integration tests | `uv run pytest tests/integration/test_orchestrator_integration.py` | Green after the removals |

## Completion criteria

- No name-level claim in this file asserts recording that no code performs (REQ-005, AC-002).
- No fixture sets the removed mapping (REQ-006, AC-004).

## Out of Scope

- The state field removal (row 1); the added display test (companion of row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Remove the fixture assignment and the two unbacked cases per Procedure (REQ-005, REQ-006) | Completed | 2026-12-20 | 2026-12-21 | Pins verified at HEAD `7dd780828`; fixture `:67` assignment removed in the same commit as the state field (row 1), and test_handle_turn_records_latency_on_success `:318-331` and test_handle_turn_records_latency_on_error `:333-343` removed — their names claimed recording no code performs, backed only by the `is not None` assertions at `:330` and `:342` |
| 9 | Run the validation sequence (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/integration/test_orchestrator_integration.py` green (integration marker excluded by the default filter, so the file was run directly); no name-level recording claim remains in this file |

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
- **Requirement ID**: `REQ-005`, `REQ-006`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `tests/integration/test_orchestrator_integration.py`
