## Goal
Reword the `UnavailableWriter` docstring so it no longer cites the closed Known Issue; behavior unchanged (REQ-008, fallout).

## Scope
**Release unit**: N/A: not part of a release unit
One docstring in `scripts/audit_store/client.py`. No code change.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- The class stays: it is the explicit unavailable state for a process whose Writer cannot be reached and for tests; only its description changes.
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.

## Design decisions
- Describe the class as the explicit unavailable Writer state (a process with no reachable Writer), citing ADR-018 INV-04, without the closed identifier.

## Alternatives considered
N/A: a comment-only edit.

## Implementation
### Target file
`scripts/audit_store/client.py`
### Procedure
1. Edit the docstring of `UnavailableWriter`: say it is the explicit state of a process whose Writer cannot be reached, so an append is refused with `AuditUnavailableError` and never read as success (INV-04); drop the clause that there is no Writer yet.

### Method
Docstring edit only; run the existing client tests.

### Details
- The first sentence of the class docstring is the only text that names the closed item.

## Compatibility considerations
N/A: no behavior or signature change.

## Security considerations
N/A: comment only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on `scripts/audit_store/client.py`.
- `uv run pytest tests/audit_store/test_client.py -q`.
- `rg -n "SHARED-009" scripts/audit_store/client.py` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The docstring cites no closed identifier and the client tests pass with no code change (REQ-008).

## Out of Scope
- Any behavior of `AuditClient`, `UnavailableWriter` or the `AuditWriter` protocol; comments in tests.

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
- **Requirement ID**: REQ-008 (fallout: the docstring cites the closed Known Issue)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/audit_store/client.py`
