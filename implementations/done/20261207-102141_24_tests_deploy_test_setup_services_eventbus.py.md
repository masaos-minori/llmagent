## Goal
Disable the Writer start in the Event Bus readiness gate sandbox test (REQ-007). Fallout of the service script change.

## Scope
**Release unit**: N/A: not part of a release unit
`tests/deploy/test_setup_services_eventbus.py` only: the environment built by its `_run_setup` helper.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- The test runs the shipped `deploy/setup_services.sh` from a sandbox copy with a minimal environment (`_run_setup` builds it); after the service script change the script would start a real Writer unless told not to.
- The skip is the exact `AUDIT_WRITER_START=0` override of the service script row.

## Design decisions
- Add one environment entry; change no assertion, so the Event Bus gate behavior stays verified exactly as before.

## Alternatives considered
Starting a real Writer in the sandbox was rejected: it adds a second process to a test about the Event Bus gate.

## Implementation
### Target file
`tests/deploy/test_setup_services_eventbus.py`
### Procedure
1. In `_run_setup`, add `"AUDIT_WRITER_START": "0"` to the `env` dictionary passed to the script.

### Method
One dictionary entry.

### Details
- No other helper or test in the module changes.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit together with the service script row.

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the file.
- `uv run pytest tests/deploy/test_setup_services_eventbus.py -q` with at least one collected test, after the service script row is applied.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module passes against the changed service script with the Writer start disabled (REQ-007).

## Out of Scope
- Any change to the Event Bus assertions or to other test modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Add or update tests per Validation plan | Completed | 20261207-110826 | 20261207-110826 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-007 (the Event Bus sandbox test must not start a Writer)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `tests/deploy/test_setup_services_eventbus.py`
