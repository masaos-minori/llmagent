## Goal
Build the `maintenance_op` event in one function.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add `maintenance_event` (new).

## Assumptions
N/A: none

## Design decisions
- Add `maintenance_event(details: dict[str, str]) -> AuditEvent` to `events.py` (fresh `uuid4`, `time.time()`, source `maintenance`, outcome `ok`). Replace the five constructions and remove `SOURCE` and unused imports.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/audit_store/events.py`
### Procedure
Modify: add `maintenance_event` (new).
### Method
Edit in place; no behavior change.
### Details
Add `maintenance_event(details: dict[str, str]) -> AuditEvent` to `events.py` (fresh `uuid4`, `time.time()`, source `maintenance`, outcome `ok`). Replace the five constructions and remove `SOURCE` and unused imports.

### Companion test files
- `tests/audit_store/test_events.py`
  - Procedure: Modify: add a test of the envelope fields.
  - Validation: `uv run pytest tests/audit_store/test_events.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
A test pins every envelope field.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/audit_store -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg 'event_type="maintenance_op"' scripts` finds one site. Existing record assertions pass.

## Out of Scope
Record contents, append ordering, `retention_purged`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-192435 | 20261225-192435 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-192435 | 20261225-192435 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-192435 | 20261225-192435 | Implemented and verified |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-165432_auditmop001_build-the-maintenance-op.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-192153_auditmop001_build-the-maintenance-op.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-192200
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`
