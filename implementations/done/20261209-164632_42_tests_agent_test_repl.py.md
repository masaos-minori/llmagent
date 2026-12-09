## Goal
Remove the assignment of the retired Agent key `obs.audit_log_file` from the REPL test (`REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 5. No code reads `obs.audit_log_file`: it appears nowhere in `scripts/` (checked in Step 3a).

## Design decisions
- Delete one line; it is test residue from the retired Agent file log.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/agent/test_repl.py`

### Procedure
1. Delete `ctx.cfg.obs.audit_log_file = "/tmp/audit.log"` (line 86 at plan time).

### Method
- If the test builds `ctx.cfg` from a `MagicMock`, the assignment had no effect; confirm the test passes without it.

### Details
- `rg -n audit_log_file tests scripts` prints nothing afterwards.

## Compatibility considerations
Test-only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_repl.py -v`
- `uv run ruff format --check tests/agent/test_repl.py` and `uv run ruff check tests/agent/test_repl.py`; `uv run mypy --no-namespace-packages tests/agent/test_repl.py` for a Python file

## Completion criteria
- The line is gone and the REPL tests pass.

## Out of Scope
Other Agent tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the test as described in Implementation > Procedure/Method/Details | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |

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
- **Requirement ID**: `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/agent/test_repl.py`
