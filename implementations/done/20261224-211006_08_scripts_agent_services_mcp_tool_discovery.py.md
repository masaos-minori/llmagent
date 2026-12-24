## Goal
Refactor mcp_tool_discovery.py in `scripts/agent/services/mcp_tool_discovery.py`: Absorb `shared/tool_routing_validation.py`, its only importer.

## Scope
- **In-Scope**: `scripts/agent/services/mcp_tool_discovery.py`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: the sites listed in the source Issue.

## Design decisions
Sites read at HEAD. Kept unchanged: `os.path.basename`/`dirname` in `tool_policy.py` (`Path.name` drops a trailing slash, which would widen auto-approval); `"""...""".split()` flag lists in `tool_policy.py` (a literal list would be much longer and harder to review); `_coerce_path_value(val: Any)` (arbitrary JSON value).

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery.py`

### Procedure
1. Absorb `shared/tool_routing_validation.py`, its only importer.

### Method
Direct edit; refactoring only, with no behavior change.

### Details
Related requirement: REQ-001.

## Compatibility considerations
N/A: public names, signatures, and behavior are unchanged.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/agent/services/mcp_tool_discovery.py` | Unit | `uv run pytest tests/agent -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `os.path.basename`/`dirname` in `tool_policy.py` (`Path.name` drops a trailing slash, which would widen auto-approval); `"""...""".split()` flag lists in `tool_policy.py` (a literal list would be much longer and harder to review); `_coerce_path_value(val: Any)` (arbitrary JSON value).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | N/A | 2026-12-24 | 2026-12-24 | Not applied: ADR-003 names the shared module and ADR-019 does not cover shared/ |
| 2 | Validate | N/A | 2026-12-24 | 2026-12-24 | Not applied: ADR-003 names the shared module and ADR-019 does not cover shared/ |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-205521_r2mcpcall001_mcpcall-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-211004_r2mcpcall001_mcpcall-code-quality.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-211006
- **Related target files**: `scripts/agent/services/mcp_tool_discovery.py`
