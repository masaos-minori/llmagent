## Goal
Share one frame-read loop and give each maintenance kind its own method.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add `_serve_frames` and per-kind `_run_*` methods.

## Assumptions
N/A: none

## Design decisions
- Add `_serve_frames(reader, writer, limit, respond, closed_message)` where `respond(frame)` returns `(reply, keep_open)`. The maintenance refusal stays before the loop. `_execute` selects `_run_<kind>` from a mapping keyed by `request.kind`; a missing kind raises `KeyError`, which the worker turns into a store refusal.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/audit_store/writer_server.py`
### Procedure
Modify: add `_serve_frames` and per-kind `_run_*` methods.
### Method
Edit in place; no behavior change.
### Details
Add `_serve_frames(reader, writer, limit, respond, closed_message)` where `respond(frame)` returns `(reply, keep_open)`. The maintenance refusal stays before the loop. `_execute` selects `_run_<kind>` from a mapping keyed by `request.kind`; a missing kind raises `KeyError`, which the worker turns into a store refusal.

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: Modify: add both unauthorized-ordering tests and an unknown-kind test.
  - Validation: `uv run pytest tests/audit_store/test_writer_server.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Ordering tests are written against the old code first.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/audit_store -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`read_frame` has one call site in the server. Existing writer-server tests pass without changed assertions.

## Out of Scope
Capacity sampling, queue policy, protocol.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-192703 | 20261225-192703 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-192703 | 20261225-192703 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-192703 | 20261225-192703 | Implemented and verified |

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
- **Source issue**: issues/20261225-165432_auditws001_split-the-audit-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-192517_auditws001_split-the-audit-writer.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-192524
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`
