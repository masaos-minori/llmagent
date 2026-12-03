## Goal

Label the File write audit behavior in the File write/delete server document as the approved best-effort policy by reference to the audit guide (REQ-003, approved policy reference).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Section serialization with the frozen filemcp001 and filemcp003 plans: outcome wording is not restated here; it follows filemcp003.

## Design decisions

- The policy ownership stays in `mcp_02_03` (single normative source); this document adds only the reference label to the existing factual description.

## Alternatives considered

- N/A: docs-only change.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure
- In the file-write Audit bullet, on the sentence "never propagates an error", identify the behavior as the approved best-effort policy and link to `mcp_02_03_audit-logging-and-errors.md`. (Adversarial verification 2026-12-03: the sentence exists as claimed; the cited line number was accurate at generation time and its position shifted when the posture section for this document was added earlier in this plan.)

### Method

- Keep the factual sentence; add the policy label and the link only.

### Details

- Do not restate the outcome vocabulary or the `applied_audit_failed` wording owned by the filemcp003 plan.

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A: descriptive text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` — the policy reference resolves to the audit guide; no restated outcome wording.
- `uv run pytest tests/mcp_servers/file/test_file_server_audit_records.py` passes unchanged.
- `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- The write audit behavior is labeled as the approved policy by reference, with no restated outcome wording; checkers report no findings (AC-3).

## Out of Scope

- The posture sections of this document owned by the filemcp004 plan; the delete-side fail-closed policy description (already correct); the combined `22_mcp_all` document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-232414 | 20261203-232450 | Files: docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md; policy label and link to the audit guide added to the file-write Audit bullet, outcome vocabulary not restated |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-232450 | 20261203-232450 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; targeted test 7 passed |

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
- **Requirement ID**: `REQ-003` (approved best-effort policy, by reference)
- **Source issue**: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-162547_filemcp005_audit-docs-write-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-223117
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
