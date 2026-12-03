## Goal

Add per-layer destination definitions, the approved File write Layer 3 best-effort policy record, and the Layer 2/Layer 3 health-impact statement to the audit guide (REQ-001, three-layer destinations; REQ-003, approved policy; REQ-004, health impact).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Section serialization: the Write outcomes section is owned by the frozen filemcp001 and filemcp003 plans; this document's row extends the model table and records the policy/health statements only, and its wording follows filemcp003 rather than restating it.

## Design decisions

- `mcp_02_03` is the single normative source for audit policies; the policy is recorded here as an approved owner decision (2026-12-03: best-effort supplemental observability, current behavior confirmed as policy).
- Destination facts extend the existing model table without duplicating the field list; the health statement names the servers that report `audit_failure_count` — github-mcp, git-mcp, and cicd-mcp — and states that the File servers do not report one (corrected by adversarial verification 2026-12-03: `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`; `file-delete-mcp` counts internally but its `/health` does not report the count).

## Alternatives considered

- N/A: docs-only addition; no behavior change (the decision confirms current behavior).

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
- Add destination definitions to the three-layer model table (lines 24-28 name producers only): Layer 1 Agent `audit.log`; Layer 2 per-server application log `<log_dir>/<server>-mcp.log` (`scripts/mcp_servers/audit.py::_audit_log` last statement, `server_logger.info(...)`); Layer 3 dedicated files.
- Record the approved best-effort policy for File write Layer 3 in the audit-write failure policy section (line 62 already lists per-server policies; the write side is currently described only factually).
- Add the Layer 2/Layer 3 health-impact statement: no health impact for the File servers; no audit-failure path causes unsafe automatic retry.

### Method
- Keep the existing per-server policy list intact; add the File write entry as the approved policy, contrasted with the delete side's fail-closed intent policy (`scripts/mcp_servers/file/delete_service.py:90-108`).

### Details
- Do not restate the Write outcomes section or the `applied_audit_failed` field wording owned by the filemcp003 plan; link to it.

## Compatibility considerations

- N/A: docs-only change; existing links from `mcp_06_05` and `mcp_04_02` remain valid.

## Security considerations

- N/A: descriptive text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` — destinations and policy statements match code.
- `uv run pytest tests/mcp_servers/file/test_file_server_audit_records.py` passes unchanged.
- `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- Each of the three layers names its destination; the File write best-effort policy is recorded as an approved decision; the health-impact statement is present; no outcome wording is restated (AC-1, AC-3, AC-4).

## Out of Scope

- The Write outcomes section (filemcp001/filemcp003 ownership); the combined `22_mcp_all` document; Agent Layer 1 behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-232151 | 20261203-232245 | Files: docs/22_mcp/mcp_02_03_audit-logging-and-errors.md; Destination column added to the three-layer table; File write best-effort policy recorded as the approved decision, contrasted with the delete fail-closed intent policy; Health impact paragraph added. Corrected Design decisions claim: audit_failure_count is reported by github-mcp, git-mcp, and cicd-mcp, not cicd-mcp only (file-delete-mcp counts internally, does not publish it) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-232245 | 20261203-232245 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; targeted test 7 passed |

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
- **Requirement ID**: `REQ-001` (three-layer destinations), `REQ-003` (approved policy record), `REQ-004` (health impact)
- **Source issue**: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-162547_filemcp005_audit-docs-write-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-223117
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
