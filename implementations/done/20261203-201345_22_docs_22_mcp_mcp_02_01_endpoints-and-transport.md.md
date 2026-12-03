## Goal

Add the `write_outcome` field to the control response description so the documented `CallToolResponse` shape matches the implemented field, per `REQ-001` (closed-vocabulary outcome on the MCP response) and `REQ-003` (parse and retain in HTTP transport); AC-5.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The documentation update happens after the field lands in `scripts/mcp_servers/models.py` (document 01); the wording must match the implemented contract (optional field, empty default means no classified outcome).

## Design decisions

- N/A: documentation row; describe the field in the existing response-shape style of the document.

## Alternatives considered

- N/A: documentation row.

## Compatibility considerations

- The current text (line 85) describes the response as `result` and `is_error` plus metadata without the outcome; the update must state the new optional field and the closed vocabulary reference without changing the rest of the shape description.

## Security considerations

- N/A: documentation only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`docs/22_mcp/mcp_02_01_endpoints-and-transport.md`

### Procedure

- In the control response section (around line 85), add `write_outcome` to the documented field list as an optional field carrying the closed-vocabulary outcome, consistent with the metadata fields already described.

### Method

- Keep the existing structure; add the field to the shape list and note that an absent value means no classified outcome. Write in English.

### Details

- Cross-reference the write-outcome contract section in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (document 24) rather than restating the vocabulary table here.
- Verification correction (2026-12-03 recheck): the control response is documented at line 72 (response shape example) and line 75 (the field sentence); line 85 is the Request and Response Models paragraph, which names only `result` and `is_error`. Update all three places so the field list, the example, and the paragraph agree with `scripts/mcp_servers/models.py`.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` (AC-5); full sequence per `rules/toolchain.md`.

## Completion criteria

- The documented response shape includes the outcome field and matches the implementation; the docs consistency check passes.

## Out of Scope

- The combined `22_mcp_all` document is not regenerated (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: example, field sentence, and models paragraph updated; cross-reference to document 24's write-outcomes section |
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
- **Requirement ID**: `REQ-001` (closed-vocabulary outcome on the MCP response), `REQ-003` (parse and retain in HTTP transport)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`
