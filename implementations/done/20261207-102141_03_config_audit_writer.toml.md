## Goal
Create `config/audit_writer.toml` with the owner-approved initial values (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
One new configuration file. The loader and its tests are other rows.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- Approved values (2026-12-07): store `/opt/llm/db/audit.sqlite`, frame limit 16384 bytes, queue 256, request timeout 5 seconds, uid allow-list empty (the Writer's own uid).
- The file is copied to the deployment by an explicit line in `deploy/deploy.sh` (Plan row 16), per the rule in `rules/env.md` for new configuration files.
- The file has no secret.

## Design decisions
- Top-level keys, no sections, one comment per key stating its meaning and that the value is approved and adjustable.
- No socket path key: the socket path is a shared constant (Plan Assumptions).

## Alternatives considered
N/A: the owner approved a separate Writer configuration file (2026-12-07).

## Implementation
### Target file
`config/audit_writer.toml` (new)
### Procedure
1. Create `config/audit_writer.toml` with `store_path`, max_frame_bytes, queue_bound, request_timeout_seconds and allowed_uids (empty list) and a header comment naming ADR-018 and stating that no client reads this file.
2. Confirm it loads with the loader of the preceding row.

### Method
Plain TOML; comments in English.

### Details
- The header comment states that an empty allowed_uids allows only the Writer's own uid.

## Compatibility considerations
N/A: new file; nothing reads it until the Writer starts.

## Security considerations
N/A: no secret; the default allow-list is the narrowest.

## Rollback considerations
N/A: revert the commit (new file).

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -q` (its shipped-file case loads this file).
- `git add -N config/audit_writer.toml`, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The file exists with exactly the approved values and loads through `load_writer_config` (REQ-002).

## Out of Scope
- The loader, the tests, and the deployment copy line (their own rows).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | Fallout: tests/agent/test_http_lifecycle_env_allowlist_integration.py registers audit_writer.toml as an other-process config; plan amendment refused (archived plan), reported instead. |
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
- **Requirement ID**: REQ-002 (the Writer configuration file with the approved initial values)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `config/audit_writer.toml`
