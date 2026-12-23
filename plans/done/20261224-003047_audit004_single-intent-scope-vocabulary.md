## Goal
- Intent and hold-scope constants are each defined once.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after audit001.

## Background
- `INTENT_EVENT_TYPES` and `INTENT_OUTCOME` are in `writer_server.py` and `retention.py`; `SCOPE_ALL` and `SCOPE_STREAM_PREFIX` in `maintenance_protocol.py` and `retention.py`.

## Problem
Capacity refusal and purge protection can drift apart.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Put the intent vocabulary in `events.py` and import the scope grammar from its owner `maintenance_protocol.py`.

## Requirements
- `REQ-001`: `INTENT_EVENT_TYPES` and `INTENT_OUTCOME` are defined only in `events.py`.
- `REQ-002`: `SCOPE_ALL` and `SCOPE_STREAM_PREFIX` are defined only in `maintenance_protocol.py`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Modify: add `INTENT_EVENT_TYPES` and `INTENT_OUTCOME`. | The event contract module is imported by every user. | REQ-001; AC-1 | `EVENT_TYPES` vocabulary block (checked in Step 2) | `tests/audit_store/test_events.py` | Verified |
| `scripts/audit_store/writer_server.py` | Modify: delete the local intent constants and import them from `events`. | Duplicate definition. | REQ-001; AC-1 | `INTENT_EVENT_TYPES` in `writer_server` (checked in Step 2) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/retention.py` | Modify: delete the local intent and scope constants and import them from `events` and `maintenance_protocol`. | Duplicate definitions can drift. | REQ-001, REQ-002; AC-1, AC-2 | `retention` constants block (checked in Step 2) | `tests/audit_store/test_retention.py` | Verified |
| `scripts/mcp_servers/audit_reconciler.py` | Modify: import the intent constants from `audit_store.events` instead of `writer_server`. | `writer_server` no longer defines them. | REQ-001; AC-1 | `from audit_store.writer_server import INTENT_EVENT_TYPES, INTENT_OUTCOME` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Owner of the scope grammar | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg '^INTENT_(EVENT_TYPES|OUTCOME)' scripts` matches only `events.py` and `lint-imports` passes.
- `AC-2` (`REQ-002`): `rg '^SCOPE_(ALL|STREAM_PREFIX)' scripts` matches only `maintenance_protocol.py`.

## Tests
- Existing retention, writer server, and protocol tests.

## Documentation Impact
N/A: no document names the constants' home.

## Assumptions
- No test imports the constants from the old modules.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/retention.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/mcp_servers/audit_reconciler.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Values are identical. `maintenance_protocol` imports only `ipc_protocol`, so `retention` importing it creates no cycle.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001, REQ-002; `scripts/audit_store/events.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/retention.py`, `scripts/mcp_servers/audit_reconciler.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest  | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An import cycle → **Mitigation**: Run `lint-imports` and the audit tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-022143 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004326_01_scripts_audit_store_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004326_02_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004326_03_scripts_audit_store_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004326_04_scripts_mcp_servers_audit_reconciler.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235646_audit004_single-intent-scope-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003047
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/audit_store/events.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/retention.py`, `scripts/mcp_servers/audit_reconciler.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/events.py` | 1 | AC-1 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/writer_server.py` | 1 | AC-1 | `tests/audit_store/test_writer_server.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/retention.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_retention.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/retention.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_retention.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/audit_reconciler.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004326 -->
