## Goal

Update the stats fixture so the removed mapping is no longer passed as state, keeping the ADR-cited case green (REQ-006, AC-004; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 15 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this integration test file, one fixture keyword argument at `:363`.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: `stat_latency={}` at `:363` in the stats fixture; the case is the CI evidence for `ADR-008` INV-23 in `docs/10_adr/adr_01_index.md:234` (`tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath`), which must keep passing after the fixture change (checked in Step 3).
- The ADR evidence line stays valid: the case itself is not changed, only the kwargs of the fixture it builds.

## Design decisions

- Deletion of the keyword argument on the recorded branch; no test logic changes.

## Alternatives considered

- Keeping an empty mapping argument for compatibility: rejected; the dataclass field it fills is removed in the same commit (row 1).

## Implementation
### Target file
`tests/integration/test_capacity_policy_invariant.py`

### Procedure

Remove the `stat_latency={}` keyword argument at `:363`. No other fixture or assertion changes.

### Method

Fixture cleanup in the same commit as the field removal (row 1).

### Details

- `TestInvariantPerOwningPath` must still pass; the ADR-cited evidence line is not edited.

## Compatibility considerations

- No other file reads this fixture.

## Security considerations

- N/A: fixture cleanup.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| ADR-cited case | `uv run pytest tests/integration/test_capacity_policy_invariant.py` | Pass |

## Completion criteria

- No fixture in this file passes the removed mapping (REQ-006, AC-004).

## Out of Scope

- The state field removal (row 1); `docs/10_adr/adr_01_index.md` (read only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Remove the fixture keyword argument at `:363` per Procedure (REQ-006) | Completed | 2026-12-20 | 2026-12-21 | Pin verified at HEAD `7dd780828`; `stat_latency={}` removed from the stats fixture in the same commit as the state field (row 1) |
| 9 | Run the validation sequence (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/integration/test_capacity_policy_invariant.py` green; the ADR-cited case `docs/10_adr/adr_01_index.md:234` (ADR-008 INV-23, `TestInvariantPerOwningPath`) stays passing, 9 passed |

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
- **Related target files**: `tests/integration/test_capacity_policy_invariant.py`
