## Goal

Make the turn-entry gate refuse replay for a no-auto-retry outcome.

## Scope
**Release unit**: C replay and recovery gate

Phase 4 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 09): Modify: the replay-directive gate must skip a row whose write outcome is in the no-auto-retry set, so `retry_class` alone cannot authorize a replay.

## Assumptions

- Baseline (2026-12-04): `build_turn_control_message()` lines 183-229, `_build_replay_directives()` lines 231-241, unreplayable condition at line 223.
- The outcome is recorded only in the audit event (UNK-04, closed 2026-12-04), so the gate reads the outcome through the audit path, not through a state member.

## Design decisions

- The gate builds directives from `interrupted` retryable rows only; the outcome rule has no enforcement point today.

## Alternatives considered

N/A: `retry_class` alone accepting a no-auto-retry row is the state the plan removes.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
Skip a row whose write outcome is in the no-auto-retry set when building replay directives.

### Method
Read `NO_AUTO_RETRY_OUTCOMES` from `scripts/shared/write_outcome.py` at the existing unreplayable condition.

### Details
No new state or field is added for the outcome.



## Compatibility considerations

The engine reads the state vocabulary and the shared mapping; behavior change is limited to the directive gate.

## Security considerations

Fail-closed: no automatic retry for a no-auto-retry outcome.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/workflow/test_workflow_engine.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The gate skips a no-auto-retry row and the assertion passes.

## Out of Scope

The stale classification, which Plan row 5 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the tests named by Related Tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-003, REQ-007; AC-4, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
