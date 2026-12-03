## Goal

State that the File delete formatter warning derives from the structured outcome, keeping the already-resolved filemcp002 wording consistent, per `REQ-004` (populate from completion-audit failures) and `REQ-005` (formatter output, no text-parsing control flow); AC-5.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The documentation update happens after the formatter change lands (document 07); the wording must match the implemented behavior.
- Serialization: the pending filemcp005 plan finalizes the `applied_audit_failed` policy wording after this Plan; this Plan owns the formatter-delivery wording here and must not pre-write filemcp005's policy record.

## Design decisions

- N/A: documentation row; describe the structured-field derivation as implemented.

## Alternatives considered

- N/A: documentation row.

## Compatibility considerations

- The current `applied_audit_failed` section describes display-text delivery; after this change the warning comes from the structured field, and the section must say so without changing the filemcp002-consistent warning wording itself.

## Security considerations

- N/A: documentation only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure

- In the File delete section, state that the audit-failure warning is rendered from the structured `write_outcome` field and that display text is secondary and never parsed for control flow.
- Keep the existing warning wording consistent with the resolved filemcp002 wording.

### Method

- Keep the existing section structure; write in English.

### Details

- Do not add posture/operational content owned by the filemcp004 plan (section-serialization boundary recorded in the Plan).

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` (AC-5); full sequence per `rules/toolchain.md`.

## Completion criteria

- The formatter section describes structured-outcome derivation; no text-parsing control-flow wording remains; the docs consistency check passes.

## Out of Scope

- The combined `22_mcp_all` document is not regenerated (Plan Out-of-Scope); filemcp004 posture sections; filemcp005 policy record.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: warning stated as derived from the structured write_outcome field; display text secondary and never parsed; filemcp002-consistent wording kept |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |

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
- **Requirement ID**: `REQ-004` (populate from completion-audit failures), `REQ-005` (formatter output, no text-parsing control flow)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
