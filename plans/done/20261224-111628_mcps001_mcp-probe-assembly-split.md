## Goal
- `_probe_single_server_with_interpretation` is radon B or better with unchanged output.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `scripts/agent/services/mcp_status.py:166-278`: the method probes one MCP server, merges
  the HTTP interpretation with lifecycle/process state, logs warnings, and builds the
  `McpProbeResult` row shown by `/mcp status`.
- radon cc (measured 2026-12-24): `M 166:4 McpStatusService._probe_single_server_with_interpretation
  - D (22)`. The module's other hotspot, `_get_http_status_with_interpretation` (C(11)), is
  out of scope.
- D(22) factors (code reading, 2026-12-24): six `snapshot.x if snapshot else None`-style
  ternaries (L259-263 plus `managed` at L259 and `termination_outcome` at L221-223), the
  interpretation conditional-copy block (L203-210, gated on a non-empty dict body per the
  mcpcallref010 comment), and the `restart_recommended` / `operator_action_required` merge
  conditions (L224-227, the REQ-009 unconfirmed-state rules).
- The logic itself is correct and flat; the decision count comes from assembly volume, not
  branching logic. Existing coverage: `tests/agent/services/test_agent_mcp_status.py`.

Adversarial verification (2026-12-24):
- Confirmed D(22).
- The Issue's two helpers alone leave the method at C(13) (prototype measurement), so its B acceptance criterion needs two more helpers.

## Problem
Any change to one field's derivation requires re-reading the whole 113-line method: snapshot
None handling, interpretation gating, merge conditions, logging, and the 28-field literal
interleave. The repeated ternaries make the managed-versus-unmanaged server distinction easy
to get wrong when adding a field, on a user-facing status surface.

## Reason for Change
Pure maintainability: the extraction concentrates each derivation in one named place, lowers
the method's decision count, and keeps the literal auditable field by field. No behavior
change is intended; the existing suite is the characterization baseline.

## Implementation Intent
Move each derivation and the logging out of the method into module helpers in the same file.

## Requirements
- `REQ-001`: The method is radon B or better and each helper C or better.
- `REQ-002`: Every `McpProbeResult` value, log line, and call order is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify: add four helpers and rewire the method. | The method is D(22). | REQ-001, REQ-002; AC-1, AC-2 | `radon cc` D(22) (checked in Step 2) | `tests/agent/services/test_agent_mcp_status.py` | Verified |
| `tests/agent/services/test_agent_mcp_status.py` | Modify: add helper tests. | The helpers need direct cases. | REQ-001, REQ-002; AC-1, AC-2 | existing suite (checked in Step 2) | `tests/agent/services/test_agent_mcp_status.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/models.py` | The result type | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `radon cc` reports the grades.
- `AC-2` (`REQ-002`): The existing suite passes unedited and the new helper tests pass.

## Tests
- Characterization suite unchanged, plus helper cases.

## Documentation Impact
None: no behavior change.

## Assumptions
- The logger of the new function is the module logger, so log records keep their logger name.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/services/test_agent_mcp_status.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Four module functions: `_lifecycle_fields(snapshot)` and `_interpretation_fields(interp, body)` as in the Issue, plus `_server_tier(ctx, key)` and `_log_probe_findings(key, dependencies, parse_failure_reason)`. With only the first two the method stays at C(13); a prototype with all four measured B(8). Call order (tier, HTTP probe, health, lifecycle) and log lines are unchanged.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/agent/services/mcp_status.py`, `tests/agent/services/test_agent_mcp_status.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/services/test_agent_mcp_status.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A value changes during the move → **Mitigation**: The existing suite stays unedited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-112844 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-112113_01_scripts_agent_services_mcp_status.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-105141_mcps001_mcp-probe-assembly-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-111628
- **Evidence revision**: b261eb7d09f2bffb008659958a37a03209c307eb
- **Related target files**: `scripts/agent/services/mcp_status.py`, `tests/agent/services/test_agent_mcp_status.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_agent_mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/services/test_agent_mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-112113 -->
