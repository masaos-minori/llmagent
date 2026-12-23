## Goal
- Remove the exception wording from the Verification sentence that names the input-schema-source check, since no exception remains (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Verification sentence of `docs/22_mcp/mcp_07_tool_schema_export_policy.md`.
- Not in scope: any other paragraph.

## Assumptions
- The sentence was added by the mcpconv004 Plan: it ends with `, except where a dated exception record names the module.`
- This procedure runs after the guard procedure (seq 8).
- Overlap judgment: no other open Plan edits this file.

## Design decisions
- The sentence keeps naming the test and the rule, without the exception clause; the mechanism for a future exception stays documented in the test module.

## Alternatives considered
- N/A: a one-sentence documentation edit.

## Implementation
### Target file
`docs/22_mcp/mcp_07_tool_schema_export_policy.md`

### Procedure
1. Edit the sentence under `### Verification`.

### Method
- Replace `except where a dated exception record names the module.` with nothing, ending the sentence with `build_input_schema()`.` (so it reads: scans the tools modules statically and fails an `inputSchema` that is not built through `build_input_schema()`).

### Details
- Confirm the document no longer contains the word `exception` in that sentence (AC-5) and that no other line changed.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Docs gates pass |

## Completion criteria
- `mcp_07` no longer mentions an exception (AC-5).

## Out of Scope
- Code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the Verification sentence | Completed | 20261223-074134 | 20261223-074134 | exception clause removed from the Verification sentence |
| 2 | Run the documentation gates | Completed | 20261223-074134 | 20261223-074134 | run_validation_gates.py docs gates pass |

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
- **Requirement ID**: REQ-005 (the mcp_07 sentence no longer mentions an exception)
- **Source issue**: issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065534
- **Related target files**: `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
