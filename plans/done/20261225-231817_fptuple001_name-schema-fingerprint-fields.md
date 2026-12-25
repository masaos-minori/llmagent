## Goal
- Name the schema fingerprint entry fields without changing comparisons, messages, or the persisted audit stamp.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: DDL normalization rules and the name-only classification rule (filed separately as schemagate001).
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`TableEntry` is a positional six-element tuple read by index.

## Reason for Change
See the source Issue.

## Implementation Intent
A NamedTuple with the same layout; compare by attribute.

## Requirements
- `REQ-001`: TableEntry is a NamedTuple of the same six slots, slot two named columns_or_definition; no numeric indexing remains; comparison results and messages are unchanged.
- `REQ-002`: fingerprint_text produces the same audit stamp for the same schema (orjson does not serialize tuple subclasses without a default).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/schema_fingerprint.py` | Introduce the NamedTuple and use attribute names. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/shared/schema_fingerprint.py` `_raise_first_difference` (checked in Step 2) | `tests/shared/test_schema_fingerprint.py` | Verified |
| `scripts/audit_store/identity.py` | Serialize the named tuples as arrays. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/audit_store/identity.py` `fingerprint_text` (checked in Step 2) | `tests/audit_store/test_ddl.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): TableEntry is a NamedTuple of the same six slots, slot two named columns_or_definition; no numeric indexing remains; comparison results and messages are unchanged. `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q` passes.
- `AC-2` (`REQ-002`): fingerprint_text produces the same audit stamp for the same schema (orjson does not serialize tuple subclasses without a default). `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q`.
- `REQ-002`: `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q`.

## Documentation Impact
N/A: internal type.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/schema_fingerprint.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/identity.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- Separate columns and definition fields would change the serialized layout and so the audit stamp; one slot keeps it.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/shared/schema_fingerprint.py`, `scripts/audit_store/identity.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: The audit stamp or a refusal changes. → **Mitigation**: A test compares the stamp with the plain-tuple serialization; existing refusal tests run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-232341 | 20261225-232341 |  |
| 2 | Phase 2 | Completed | 20261225-232341 | 20261225-232341 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-231823_01_scripts_shared_schema_fingerprint.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-231823_02_scripts_audit_store_identity.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211414_fptuple001_name-schema-fingerprint-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-231817
- **Evidence revision**: a5b089cb5409ce9afc0b77d66a937d3b4144041a
- **Related target files**: `scripts/shared/schema_fingerprint.py`, `scripts/audit_store/identity.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/schema_fingerprint.py` | 1 | AC-1 | `tests/shared/test_schema_fingerprint.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/identity.py` | 1 | AC-2 | `tests/audit_store/test_ddl.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-231823 -->
