## Goal
- Delete the legacy write-audit field builder.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Audit emission in `scripts/mcp_servers` and `scripts/agent`.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`build_write_audit_fields()` and `AUDIT_PHASES` have no production consumer and the module docstring claims otherwise.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Delete the builder and its phase set; describe the module as the write-outcome vocabulary only.

## Requirements
- `REQ-001`: The builder and `AUDIT_PHASES` no longer exist and no text claims a server uses them.
- `REQ-002`: `WriteOutcome`, its constants, `NO_AUTO_RETRY_OUTCOMES` and the audit event contract are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/write_outcome.py` | Modify: remove the builder and phase set; rewrite the docstring. | Dead record shape with a false docstring. | `REQ-001`, `REQ-002` | `build_write_audit_fields`, `AUDIT_PHASES` (checked in Step 2) | `tests/shared/test_write_outcome.py` | Verified |
| `scripts/audit_store/events.py` | Modify: drop the docstring line naming the builder. | Names a removed function. | `REQ-001`, `REQ-002` | module docstring normalization map (checked in Step 2) | `tests/audit_store` | Verified |
| `tests/shared/test_write_outcome.py` | Modify: delete the tests of the removed symbols. | Imports removed names. | `REQ-001` | imports `build_write_audit_fields` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify: remove the `AUDIT_PHASES` citation. | Cites a removed symbol. | `REQ-001` | correlation note (checked in Step 2) | documentation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/error_codes.py` | Closed code set of the live contract. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'build_write_audit_fields|AUDIT_PHASES' scripts tests docs` returns nothing.
- `AC-2` (`REQ-002`): `tests/shared/test_write_outcome.py` and `tests/audit_store` pass.

## Tests
`uv run pytest tests/shared/test_write_outcome.py tests/audit_store -q` (`REQ-001`).

## Documentation Impact
Remove one citation in the audit logging document.

## Assumptions
- No out-of-tree caller exists.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/write_outcome.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/events.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_write_outcome.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Delete the builder and its phase set; describe the module as the write-outcome vocabulary only.

## Implementation steps
1. **Phase 1: write_outcome.py**
   - [ ] Update `scripts/shared/write_outcome.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: events.py**
   - [ ] Update `scripts/audit_store/events.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: test_write_outcome.py**
   - [ ] Update `tests/shared/test_write_outcome.py` as its target row states (`REQ-001`)
4. **Phase 4: mcp_02_03_audit-logging-and-errors.md**
   - [ ] Update `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/write_outcome.py` | Unit | `uv run pytest tests/shared/test_write_outcome.py tests/audit_store -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A removed check was an active control. → **Mitigation**: `validate_event()` stays the enforcement point for audit records.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `write_outcome.py` | Completed | — | 20261225-194630 |  |
| 2 | Update `events.py` | Completed | — | 20261225-194630 |  |
| 3 | Update `test_write_outcome.py` | Completed | — | 20261225-194630 |  |
| 4 | Update `mcp_02_03_audit-logging-and-errors.md` | Completed | — | 20261225-194630 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-194551_01_scripts_shared_write_outcome.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-194551_02_scripts_audit_store_events.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-194551_04_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170228_wraudit001_remove-legacy-audit-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-194545
- **Evidence revision**: b51bd8de57c0211cab95e59a1a14ab18f0c6b99b
- **Related target files**: `scripts/shared/write_outcome.py`, `scripts/audit_store/events.py`, `tests/shared/test_write_outcome.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/shared/write_outcome.py` | 1 | AC-1 | `tests/shared/test_write_outcome.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/shared/write_outcome.py` | 1 | AC-2 | `tests/shared/test_write_outcome.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/events.py` | 2 | AC-1 | `tests/audit_store` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/events.py` | 2 | AC-2 | `tests/audit_store` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/shared/test_write_outcome.py` | 3 | AC-1 | `tests/shared/test_write_outcome.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 4 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-194551 -->
