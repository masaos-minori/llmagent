## Goal
- Share one frame-read loop and give each maintenance kind its own method.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Capacity sampling, queue policy, protocol.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Duplicated loop and one long dispatch chain.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Add `_serve_frames(reader, writer, limit, respond, closed_message)` where `respond(frame)` returns `(reply, keep_open)`. The maintenance refusal stays before the loop. `_execute` selects `_run_<kind>` from a mapping keyed by `request.kind`; a missing kind raises `KeyError`, which the worker turns into a store refusal.

## Requirements
- `REQ-001`: One frame-read loop.
- `REQ-002`: Authorization order, limits, replies, log messages and worker ownership are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Modify: add `_serve_frames` and per-kind `_run_*` methods. | Duplicated loop and long chain. | `REQ-001`, `REQ-002` | `_handle_connection`, `_handle_maintenance_connection`, `_execute` (checked in Step 2) | `tests/audit_store/test_writer_server.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Modify: add both unauthorized-ordering tests and an unknown-kind test. | Orderings are unpinned. | `REQ-001`, `REQ-002` | `TestAuthentication` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Closed kind vocabulary. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `read_frame` has one call site in the server.
- `AC-2` (`REQ-002`): Existing writer-server tests pass without changed assertions.

## Tests
`uv run pytest tests/audit_store -q` (`REQ-001`, `REQ-002`).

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
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Add `_serve_frames(reader, writer, limit, respond, closed_message)` where `respond(frame)` returns `(reply, keep_open)`. The maintenance refusal stays before the loop. `_execute` selects `_run_<kind>` from a mapping keyed by `request.kind`; a missing kind raises `KeyError`, which the worker turns into a store refusal.

## Implementation steps
1. **Phase 1: writer_server.py**
   - [ ] Update `scripts/audit_store/writer_server.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_writer_server.py**
   - [ ] Update `tests/audit_store/test_writer_server.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: Authorization order changes. → **Mitigation**: Ordering tests are written against the old code first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `writer_server.py` | Completed | — | 20261225-192703 |  |
| 2 | Update `test_writer_server.py` | Completed | — | 20261225-192703 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-192524_01_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165432_auditws001_split-the-audit-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-192517
- **Evidence revision**: dc9b697f2a43f7a65ceb79fd7bbf92eb778b68cb
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/writer_server.py` | 1 | AC-1 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/writer_server.py` | 1 | AC-2 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/audit_store/test_writer_server.py` | 2 | AC-1 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/audit_store/test_writer_server.py` | 2 | AC-2 | `tests/audit_store/test_writer_server.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-192524 -->
