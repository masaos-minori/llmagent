## Goal
- Configured grep and outline values apply when a request omits them.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Shipped values and the other request defaults.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Request models supply non-null literals.

## Reason for Change
See the source Issue.

## Implementation Intent
Default the four fields to None and cap the two cap fields.

## Requirements
- `REQ-001`: A call that omits a field uses the configured value.
- `REQ-002`: A request cannot exceed the configured max_chars_per_match or max_outline_depth.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/mdq_models.py` | Modify the file to default four request fields to None and update descriptions. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/mdq_models.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify the file to cap `max_depth` and `max_chars_per_match` by configuration. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/mcp_servers/mdq/mdq_service.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Create the new file to use configured values that differ from the old literals. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/mcp_servers/mdq/` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify the file to state default and cap behavior. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `docs/22_mcp/mcp_04_04_mdq.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/mdq_mcp_server.toml` | Comments already describe the intended behavior. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A call that omits a field uses the configured value.
- `AC-2` (`REQ-002`): A request cannot exceed the configured max_chars_per_match or max_outline_depth.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.
- `REQ-002`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Documentation Impact
Defaults and caps of grep and outline.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/mdq_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Create | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- Owner decision (recommended option): `max_depth` is a cap as well as the default.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/mcp_servers/mdq/mdq_models.py` (REQ-001).
2. **Phase 2**
   - [x] Change `scripts/mcp_servers/mdq/mdq_service.py` (REQ-002).
3. **Phase 3**
   - [x] Change `tests/mcp_servers/mdq/test_mdq_config_defaults.py` (REQ-001, REQ-002).
4. **Phase 4**
   - [x] Change `docs/22_mcp/mcp_04_04_mdq.md` (REQ-001, REQ-002).
5. **Phase 5**
   - [x] Run the validation plan (`REQ-001`, `REQ-002`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A published schema default disappears for four fields. → **Mitigation**: The description names the configured value; shipped values equal the old literals.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |
| 4 | Phase 4 | Completed |  |  |  |
| 5 | Phase 5 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-010724_mdqcfg001_apply-configured-mdq-grep.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-012600
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_config_defaults.py`, `docs/22_mcp/mcp_04_04_mdq.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_models.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 2 | AC-2 | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_config_defaults.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 4 | AC-1, AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 4 | AC-1, AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-012607 -->
