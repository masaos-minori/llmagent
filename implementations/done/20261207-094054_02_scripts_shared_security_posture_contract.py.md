## Goal
Remove `server.audit_log_writable` from the `file_delete` entry of the shared posture contract, so the contract no longer requires a check on a path file-delete-mcp never writes (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
One tuple entry in `REQUIRED_CHECK_IDS` for `file_delete`, plus the test that pins the tuple as a companion. The `github` entry keeps its own `server.audit_log_writable`.

## Assumptions
- The check describes the retired `delete_audit.log` file: no code reads the path, and its records go through the audit client (Plan Step 3; `scripts/mcp_servers/file/delete_service.py`, `DeleteFileService._write_audit_log`).
- ADR-018 INV-02 forbids a client store path key, so removing the check reintroduces no value and needs no owner decision beyond the Plan's recorded judgment.
- Overlap and ordering: Phase 2 rows are applied in sequence (this row, then `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/write_service.py`, then the file-server tests). The file-delete validator output must equal this tuple, so the file-server tests pass only once the delete service row is also applied.
- Only the `file_delete` tuple changes; `SecurityPosture.__post_init__` (cyclomatic grade C, pre-existing) is not touched.

## Design decisions
- Remove the entry rather than keep it as `not_applicable`: a permanent `not_applicable` row would still publish a check about a retired file.
- Do not touch the `github` tuple; github-mcp's check belongs to the legacy cutover Issue.

## Alternatives considered
Keeping the check as an always-`not_applicable` entry was rejected: it keeps a contract row and a documented behavior for something that no longer exists.

## Implementation
### Target file
`scripts/shared/security/posture_contract.py`
### Procedure
1. In `scripts/shared/security/posture_contract.py`, delete the `"server.audit_log_writable"` item from the `file_delete` tuple of `REQUIRED_CHECK_IDS`, leaving `server.allowed_dirs_configured`, `server.allowed_dirs_exist` and `server.allowed_root_protected`.
2. Leave the `github` tuple, `COMMON_CHECK_IDS` and every other tuple unchanged.

### Method
Single-line deletion inside a tuple literal; no logic changes.

### Details
- The `file_delete` tuple currently ends with `server.allowed_root_protected` followed by `server.audit_log_writable`.
- Consumers of the contract tuple read it by server key (`scripts/mcp_servers/file/delete_service.py` validator output is compared with it by `tests/mcp_servers/file/test_file_security_validation.py`).

### Companion test files
- `tests/shared/test_security_posture_contract.py`
  - Procedure: remove `server.audit_log_writable` from the expected `file_delete` tuple only; keep the `github` tuple's entry.
  - Validation: `uv run pytest tests/shared/test_security_posture_contract.py -q` passes with at least one collected test.

## Compatibility considerations
The published `file_delete` check set loses one check id, a change to the health contract shape for file-delete-mcp. Readers that required the id see it missing; the Plan records this as a deliberate contract change (Plan UNK-01: deployed monitors outside the repository are unconfirmed).

## Security considerations
N/A: removes a posture check on a nonexistent file; no authorization or secret handling changes.

## Rollback considerations
N/A: revert the commit (one tuple entry and its pinned test).

## Validation plan
- `uv run ruff format` and `uv run ruff check` on `scripts/shared/security/posture_contract.py`, `uv run mypy scripts/shared/security/posture_contract.py`, `uv run bandit scripts/shared/security/posture_contract.py`.
- `uv run pytest tests/shared/test_security_posture_contract.py -q`.
- `rg -n "server.audit_log_writable" scripts/shared/security tests/shared` shows only the `github` entry.
- After the delete service row is applied: `uv run pytest tests/mcp_servers/file tests/shared -q`.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The `file_delete` tuple no longer contains `server.audit_log_writable` and the `github` tuple still does (REQ-003).
- The pinned test agrees with the contract (REQ-003).

## Out of Scope
- The validator and the health view in the file-delete service and server (their own rows).
- Any change to the `github` check, `COMMON_CHECK_IDS` or the contract version.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-101552 | Stale check clean; freshness: source issue already archived in issues/done/ (only difference from revision 0490a61b9402 is the archival move, unrecorded=0); source verified before editing: file_delete tuple ended with server.audit_log_writable, github tuple keeps it. Applied: removed the item from the file_delete tuple. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-101750 | Companion test updated: removed server.audit_log_writable from the expected file_delete tuple (tests/shared/test_security_posture_contract.py); github tuple entry kept (line 53). tests/shared: 1823 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-101750 | ruff format/check, mypy, bandit pass. rg shows only the github entry in both the contract and the pinned test = completion criteria met. Expected interim failure: tests/mcp_servers/file/test_file_security_validation.py::TestFileDeleteCheckSet::test_ids_match_the_frozen_contract still fails because the validator emits the id until Plan row 03 (delete_service.py) is applied; re-run at end of batch. Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A: the configuration inventory line is owned by Plan row 14. |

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
- **Requirement ID**: REQ-003 (retire the file-delete `server.audit_log_writable` check from the shared posture contract)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `scripts/shared/security/posture_contract.py`, `tests/shared/test_security_posture_contract.py`
