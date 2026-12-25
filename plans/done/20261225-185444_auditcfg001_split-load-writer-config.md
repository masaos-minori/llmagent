## Goal
- Split `load_writer_config` and derive the accepted keys from `WriterConfig`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Value limits and defaults.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Keys are listed twice and the loader is about 110 lines.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
`_KEYS` moves below the dataclass. A `_read(raw, key, check)` helper takes the default from the dataclass (tuple defaults become lists for `_uids`). Groups are read in the current order: store path, sampling interval, six thresholds, pair checks (`free_disk`, `store_size`, `wal_size`), two directories, then the remaining keys in the current keyword order.

## Requirements
- `REQ-001`: `_KEYS` derives from `dataclasses.fields(WriterConfig)`; the loader is under 50 lines and writes each key once.
- `REQ-002`: Accepted keys, defaults, messages and first-error order are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/writer_config.py` | Modify: derive `_KEYS`, add grouped readers, shorten `load_writer_config`. | Keys are listed twice and the loader is about 110 lines. | `REQ-001`, `REQ-002` | `_KEYS` literal and `load_writer_config` body (checked in Step 2) | `tests/audit_store/test_writer_config.py` | Verified |
| `tests/audit_store/test_writer_config.py` | Modify: add key-set, every-field-is-loaded and first-error-order tests. | Nothing pins that each accepted key is read, or the error order. | `REQ-001`, `REQ-002` | module has no such test (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/audit_writer.toml` | Shipped keys the loader must keep accepting; not modified. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The accepted keys equal the field names and `load_writer_config` is under 50 lines.
- `AC-2` (`REQ-002`): `tests/audit_store` passes with existing tests unmodified.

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
| `scripts/audit_store/writer_config.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_writer_config.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
`_KEYS` moves below the dataclass. A `_read(raw, key, check)` helper takes the default from the dataclass (tuple defaults become lists for `_uids`). Groups are read in the current order: store path, sampling interval, six thresholds, pair checks (`free_disk`, `store_size`, `wal_size`), two directories, then the remaining keys in the current keyword order.

## Implementation steps
1. **Phase 1: writer_config.py**
   - [ ] Update `scripts/audit_store/writer_config.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_writer_config.py**
   - [ ] Update `tests/audit_store/test_writer_config.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/writer_config.py` | Unit | `uv run pytest tests/audit_store/ -q` | pass | Not run on host: full suite runs once at batch end; hand off to implementation |

## Risks
- **Risk**: Validation order or a default changes. → **Mitigation**: Tests pin the order and every field; the order table is explicit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `writer_config.py` | Completed | — | 20261225-190737 |  |
| 2 | Update `test_writer_config.py` | Completed | — | 20261225-190737 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-185602_01_scripts_audit_store_writer_config.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165433_auditcfg001_split-load-writer-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-185444
- **Evidence revision**: 1f465d80d6fc6a86411235b5aa69c32424194d75
- **Related target files**: `scripts/audit_store/writer_config.py`, `tests/audit_store/test_writer_config.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/writer_config.py` | 1 | AC-1 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/writer_config.py` | 1 | AC-2 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/audit_store/test_writer_config.py` | 2 | AC-1 | `tests/audit_store/test_writer_config.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/audit_store/test_writer_config.py` | 2 | AC-2 | `tests/audit_store/test_writer_config.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-185602 -->
