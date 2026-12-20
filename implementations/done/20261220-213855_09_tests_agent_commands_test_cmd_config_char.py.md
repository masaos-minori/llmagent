## Goal

Update the fixture helper so the removed mapping is no longer set as state, keeping the existing `/stats` output tests green (REQ-006, AC-004; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 9 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this test file, the fixture assignment at `:64` (the row cites `:63`; corrected 2026-12-21).

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: fixture assignment `:64` (corrected 2026-12-21; the recorded `:63` was stale) sets the mapping as state only; the output tests at `:254,260,278` do not assert latency (checked in Step 3).
- The added display test belongs to the companion row 3's document, not here.
- The fixture must change in the same commit as the state field removal (row 1), otherwise the fixture assigns a removed attribute.

## Design decisions

- Deletion of the fixture assignment, not a retarget: on the recommended branch there is no mapping to set.

## Alternatives considered

- Keeping the assignment for the producer branch: rejected on the recorded branch; an owner override reopens this row.

## Implementation
### Target file
`tests/agent/commands/test_cmd_config_char.py`

### Procedure

Remove the fixture assignment at `:64` (corrected 2026-12-21 from the recorded `:63`). No test assertions change.

### Method

Fixture cleanup in the same commit as the field removal.

### Details

- Existing `/stats` output tests stay green; no name-level claim is affected here.

## Compatibility considerations

- No other file reads this fixture.

## Security considerations

- N/A: fixture cleanup.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Output tests | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Green after the fixture change |
| Gates | `uv run python tools/run_validation_gates.py` | Pass; mock.patch targets reach the code under test |

## Completion criteria

- No fixture sets the removed mapping (REQ-006, AC-004).

## Out of Scope

- The added display test (companion of row 3); the source removals (rows 1-4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 8 | Remove the fixture assignment at `:64` per Procedure (REQ-006) (corrected 2026-12-21 from `:63`) | Completed | 2026-12-20 | 2026-12-21 | Assignment removed in the same commit as the state field (row 1); the output tests at `:254,260,278` stayed green |
| 9 | Run the validation sequence including this document's gates (REQ-006, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/agent/commands/test_cmd_config_char.py` green; ruff format and check pass on the file; the full filtered suite ran once for the plan group |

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
- **Related target files**: `tests/agent/commands/test_cmd_config_char.py`
