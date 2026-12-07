## Goal
Remove the `AUDIT_LOG_PATH` constant and the unread `audit_log_path` parameter and field from `WriteFileService` (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`scripts/mcp_servers/file/write_service.py` plus the write-service test file as a companion. The audit append through the client (`WriteFileService._write_audit_log`) is unchanged.

## Assumptions
- `_audit_log_path` is assigned in `WriteFileService.__init__` and read nowhere in `scripts/` (Plan Step 3).
- Unlike the delete side there is no posture check on this path, so the contract and the health view are unaffected.

## Design decisions
- Remove the parameter and its default instead of leaving a deprecated argument: the only constructor callers are `build_service()` and tests.
- Keep `max_write_bytes` and `allowed_dirs` as they are.

## Alternatives considered
N/A: the parameter and constant are unread after the audit path moved to the client.

## Implementation
### Target file
`scripts/mcp_servers/file/write_service.py`
### Procedure
1. Delete the `AUDIT_LOG_PATH` constant and its comment.
2. In `WriteFileService.__init__`, drop the `audit_log_path` parameter and the `_audit_log_path` assignment and update the docstring (it mentions the audit log path).
3. In `build_service()`, drop the `audit_log_path=AUDIT_LOG_PATH` argument.

### Method
Deletion and a signature change; no logic changes.

### Details
- `WriteFileService._write_audit_log` appends through the client and never read the path.
- `scripts/mcp_servers/file/write_server.py` does not import the constant (consumer scan), so no other module changes.

### Companion test files
- `tests/mcp_servers/file/test_file_write_mcp_service.py`
  - Procedure: drop the `audit_log_path=` keyword at the two `WriteFileService(...)` constructions and the now-unused `audit_path` variable that builds a `write_audit.log` path.
  - Validation: `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py -q` passes with at least one collected test.

## Compatibility considerations
`WriteFileService` and `build_service()` lose the `audit_log_path` argument; the only callers are the companion test file and `build_service()`.

## Security considerations
N/A: removes an unread path; the append through the client and its redaction are unchanged.

## Rollback considerations
N/A: revert the commit (one module and its test file).

## Validation plan
- `uv run ruff format` and `uv run ruff check` on `scripts/mcp_servers/file/write_service.py` and the companion test file, `uv run mypy scripts/mcp_servers/file/write_service.py`, `uv run bandit scripts/mcp_servers/file/write_service.py`.
- `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py -q`.
- `rg -n "AUDIT_LOG_PATH|audit_log_path" scripts/mcp_servers/file/write_service.py tests/mcp_servers/file/test_file_write_mcp_service.py` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `WriteFileService` has no audit path constant, parameter or field (REQ-003).
- The companion test file constructs the service without the argument and passes (REQ-003).

## Out of Scope
- `WriteFileService._write_audit_log` and the write record contents.
- `scripts/mcp_servers/file/write_server.py` and its `_audit_log_safe` helper.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-102708 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing: constant at line 53 with its comment, parameter with AUDIT_LOG_PATH default, field read nowhere in scripts/ (grep: only the assignment), write_server.py does not import the constant. No procedure correction needed. Applied all 3 steps. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-102708 | Companion test edited: dropped audit_log_path= at the two WriteFileService constructions and the unused audit_path variable. pytest tests/mcp_servers/file/test_file_write_mcp_service.py: 57 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-102708 | ruff format/check, mypy, bandit pass on both files (bandit: no findings in write_service.py). rg returns no match in either file (completion criteria met). Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A: no docs/00_index.md task scope applies to this code change. Full suite + diff-cover deferred to end of plan batch. |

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
- **Requirement ID**: REQ-003 (remove the unread write audit path constant and parameter)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `scripts/mcp_servers/file/write_service.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`
