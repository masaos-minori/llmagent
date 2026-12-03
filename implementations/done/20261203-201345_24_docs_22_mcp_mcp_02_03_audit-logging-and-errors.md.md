## Goal

Replace the statement that the write outcome is not a `ToolCallResult` field; record the field contract, the closed vocabulary, and the no-auto-retry meaning enforced at the loop guard, per `REQ-003` (parse and retain in HTTP transport), `REQ-007` (record in the Agent audit), `REQ-008` (connect `NO_AUTO_RETRY_OUTCOMES`); AC-5.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The documentation update happens after the implementation rows land (documents 02, 03, 08, 09, 10, 12); the wording must match the implemented behavior.
- Serialization: this Plan owns the write-outcome wording in this document; the auditsql004 plan later extends the vocabulary section, so keep vocabulary additions out and record only what this Plan implements.

## Design decisions

- N/A: documentation row; restate the contract as implemented, not as planned intent.

## Alternatives considered

- N/A: documentation row.

## Compatibility considerations

- The Write outcomes section (lines 106-115) currently describes display-text delivery and states the outcome is not a `ToolCallResult` field; both statements become false after this Plan and must be replaced.

## Security considerations

- N/A: documentation only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure

- In the Write outcomes section (lines 106-115), replace the "not a field of `ToolCallResult`" statement with the field contract: the outcome is a typed optional field on the response, the transport DTO, and the `ToolExecEvent` audit record.
- Record that the closed vocabulary is validated at the parser boundary and that `NO_AUTO_RETRY_OUTCOMES` members are never eligible for automatic retry, enforced in `check_retry` regardless of the declared `RetryPolicy`.
- Keep the existing outcome table; update its delivery wording from display text to structured field.

### Method

- Keep the existing section structure; write in English.

### Details

- The formatter display text remains secondary; the document should not describe display text as the authoritative source after this change.
- Verification correction (2026-12-03 recheck): the Write outcomes section is lines 108-116 (header 108, the "not a field of `ToolCallResult`" sentence 110, table 112-116). The plan evidence `lines 106-115` covers that range plus the field list at line 106, which names the result fields the Agent reads (`output`, `is_error`, `request_id`, `error_type`, `execution_mode`, `side_effect_applied`, `dedup_state`); it must also name `write_outcome`, otherwise the document still contradicts the field contract.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` (AC-5); full sequence per `rules/toolchain.md`.

## Completion criteria

- No statement in the document contradicts the implemented field contract; the no-auto-retry meaning matches document 12; the docs consistency check passes.

## Out of Scope

- Vocabulary extensions (auditsql004 scope); the audit-store emitter paragraph stays as auditsql004 records it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: the not-a-field statement replaced with the field contract; table delivery wording updated to structured field; Agent-reads field list gained write_outcome; check_retry enforcement recorded |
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
- **Requirement ID**: `REQ-003` (parse and retain in HTTP transport), `REQ-007` (record in the Agent audit), `REQ-008` (connect `NO_AUTO_RETRY_OUTCOMES`)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
