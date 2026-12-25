## Goal
- Delete the unused `COMPLETION_OUTCOMES` and identity `EXTENSIONS`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Members pinned by tests (`REQUEST_KINDS`, `FINDING_REASONS`).
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
No reader; `_SELECT_COMPLETIONS` states the rule literally.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
`fmt` is rejected unless in `EXPORT_FORMATS`, so the suffix is identical.

## Requirements
- `REQ-001`: Both definitions are removed and the export suffix is `fmt`.
- `REQ-002`: Export file names and SQL text are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Delete `COMPLETION_OUTCOMES`. | No reader; `_SELECT_COMPLETIONS` states the rule literally. | `REQ-001`, `REQ-002` | only the definition matches `rg -nw COMPLETION_OUTCOMES` (checked in Step 2) | `tests/audit_store/test_retention.py` | Verified |
| `scripts/audit_store/maintenance_export.py` | Delete `EXTENSIONS`; use `fmt` as the suffix. | The map is identity over `EXPORT_FORMATS`. | `REQ-001`, `REQ-002` | one use in `resolve_export_path`, after the `EXPORT_FORMATS` guard (checked in Step 2) | `tests/audit_store/test_maintenance_export.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Caller contract of the format value; not modified. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -nw 'COMPLETION_OUTCOMES|EXTENSIONS' scripts/audit_store` returns nothing.
- `AC-2` (`REQ-002`): `tests/audit_store` passes unmodified.

## Tests
`uv run pytest tests/audit_store/ -q` (`REQ-002`).

## Documentation Impact
N/A: no document states the changed internals.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_export.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
`fmt` is rejected unless in `EXPORT_FORMATS`, so the suffix is identical.

## Implementation steps
1. **Phase 1: retention.py**
   - [ ] Update `scripts/audit_store/retention.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: maintenance_export.py**
   - [ ] Update `scripts/audit_store/maintenance_export.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Unit | `uv run pytest tests/audit_store/ -q` | pass | Not run on host: full suite runs once at batch end; hand off to implementation |

## Risks
- **Risk**: An unchecked format reaches the file name. → **Mitigation**: The `fmt not in EXPORT_FORMATS` guard precedes the name and stays.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `retention.py` | Completed | — | 20261225-190354 |  |
| 2 | Update `maintenance_export.py` | Completed | — | 20261225-190354 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-185556_01_scripts_audit_store_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-185556_02_scripts_audit_store_maintenance_export.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165433_auditdead001_remove-the-unused-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-185443
- **Evidence revision**: 1f465d80d6fc6a86411235b5aa69c32424194d75
- **Related target files**: `scripts/audit_store/retention.py`, `scripts/audit_store/maintenance_export.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/retention.py` | 1 | AC-1 | `tests/audit_store/test_retention.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/retention.py` | 1 | AC-2 | `tests/audit_store/test_retention.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_export.py` | 2 | AC-1 | `tests/audit_store/test_maintenance_export.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_export.py` | 2 | AC-2 | `tests/audit_store/test_maintenance_export.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-185556 -->
