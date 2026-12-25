## Goal
- Remove two unused shared definitions.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Dedup state vocabularies and the metrics adapter.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`mcp_dedup_metrics.WARNING_FRACTION` and `FieldRule.declared_type` have no production reader.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Delete both and name `DEFAULT_WARNING_FRACTION` in the comments.

## Requirements
- `REQ-001`: The alias and the field no longer exist.
- `REQ-002`: Error text, `field_path`, rule names and warning thresholds are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup_metrics.py` | Modify: remove the alias and reword its comment. | Unused second name for one threshold. | `REQ-001`, `REQ-002` | `WARNING_FRACTION` (checked in Step 2) | `tests/shared/test_mcp_dedup_metrics.py` | Verified |
| `scripts/shared/capacity_metrics.py` | Modify: reword the comment naming the alias. | Refers to a removed name. | `REQ-001` | comment above `DEFAULT_WARNING_FRACTION` (checked in Step 2) | `tests/shared/test_capacity_metrics.py` | Verified |
| `scripts/shared/config_field_types.py` | Modify: remove the `declared_type` field and arguments. | Unread field. | `REQ-001`, `REQ-002` | `FieldRule` (checked in Step 2) | `tests/shared/test_config_field_types.py` | Verified |
| `tests/shared/test_config_field_types.py` | Modify: remove the assertions that only read `declared_type`. | Reads the removed field. | `REQ-001` | `test_declared_type_is_exposed` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup.py` | Facade that could re-export the alias. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'declared_type|WARNING_FRACTION = DEFAULT' scripts tests` returns nothing.
- `AC-2` (`REQ-002`): `tests/shared` passes.

## Tests
`uv run pytest tests/shared -q` (`REQ-001`).

## Documentation Impact
N/A: no document names either symbol.

## Assumptions
- No out-of-tree reader exists.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup_metrics.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/shared/capacity_metrics.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/shared/config_field_types.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_config_field_types.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Delete both and name `DEFAULT_WARNING_FRACTION` in the comments.

## Implementation steps
1. **Phase 1: mcp_dedup_metrics.py**
   - [ ] Update `scripts/shared/mcp_dedup_metrics.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: capacity_metrics.py**
   - [ ] Update `scripts/shared/capacity_metrics.py` as its target row states (`REQ-001`)
3. **Phase 3: config_field_types.py**
   - [ ] Update `scripts/shared/config_field_types.py` as its target row states (`REQ-001`, `REQ-002`)
4. **Phase 4: test_config_field_types.py**
   - [ ] Update `tests/shared/test_config_field_types.py` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/mcp_dedup_metrics.py` | Unit | `uv run pytest tests/shared -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: Two rules compare equal after the field is gone. → **Mitigation**: Each rule has a distinct `name`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `mcp_dedup_metrics.py` | Completed | — | 20261225-194751 |  |
| 2 | Update `capacity_metrics.py` | Completed | — | 20261225-194751 |  |
| 3 | Update `config_field_types.py` | Completed | — | 20261225-194751 |  |
| 4 | Update `test_config_field_types.py` | Completed | — | 20261225-194751 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-194708_01_scripts_shared_mcp_dedup_metrics.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-194708_02_scripts_shared_capacity_metrics.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-194708_03_scripts_shared_config_field_types.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170228_shunused001_remove-unused-shared-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-194702
- **Evidence revision**: 816d74e31cb577dba23e9514ef96e3506d029625
- **Related target files**: `scripts/shared/mcp_dedup_metrics.py`, `scripts/shared/capacity_metrics.py`, `scripts/shared/config_field_types.py`, `tests/shared/test_config_field_types.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/shared/mcp_dedup_metrics.py` | 1 | AC-1 | `tests/shared/test_mcp_dedup_metrics.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/shared/mcp_dedup_metrics.py` | 1 | AC-2 | `tests/shared/test_mcp_dedup_metrics.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/shared/capacity_metrics.py` | 2 | AC-1 | `tests/shared/test_capacity_metrics.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/shared/config_field_types.py` | 3 | AC-1 | `tests/shared/test_config_field_types.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/shared/config_field_types.py` | 3 | AC-2 | `tests/shared/test_config_field_types.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/shared/test_config_field_types.py` | 4 | AC-1 | `tests/shared/test_config_field_types.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-194708 -->
