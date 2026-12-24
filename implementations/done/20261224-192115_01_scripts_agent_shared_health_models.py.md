## Goal
Modify `summarize_details()` and `interpret_health_body()` in `scripts/agent/shared/health_models.py`: Truncation differs by payload type and the fallback is duplicated

## Scope
- **In-Scope**: `scripts/agent/shared/health_models.py`
- **Out-of-Scope**: every other file.

## Assumptions
- The evidence recorded in the source Plan still holds: `str(extra)[:_MAX_DETAIL_SUMMARY_LEN]` and two `HealthInterpretation(` fallbacks.

## Design decisions
Private helper only; no public name changes.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/agent/shared/health_models.py`

### Procedure
1. Replace the non-string branch with `_truncate(str(extra), _MAX_DETAIL_SUMMARY_LEN)` so one call covers both types.
2. Add `_unknown_interpretation(reason)` and call it from the empty-body and parse-failure paths with their current values.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-001, REQ-002.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Unit | `uv run pytest tests/agent/shared/test_mcp_health_interpretation.py tests/agent/commands/test_cmd_mcp.py -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
Probe and startup validation DTOs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191427_agentshared002_fix-health-detail-truncation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191733_agentshared002_fix-health-detail-truncation.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192115
- **Related target files**: `scripts/agent/shared/health_models.py`
