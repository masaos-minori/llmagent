## Goal
- Add one sentence to the Verification paragraph that names the `inputSchema` source check, without restating the tool field list (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence in the `### Verification` paragraph of `docs/22_mcp/mcp_07_tool_schema_export_policy.md`.
- Not in scope: any other paragraph; the Tool Entry Contract; code.

## Assumptions
- The Verification paragraph (`docs/22_mcp/mcp_07_tool_schema_export_policy.md:24-26`) names only the export check today; the shared-source rule already sits in Design Constraints, and this sentence only names the test that keeps it.
- Overlap judgment: no other open Plan edits this file.

## Design decisions
- One sentence appended to the paragraph, in the style of its first sentence, naming `tests/mcp_servers/test_input_schema_source.py` and the rule in plain words (every `inputSchema` is built through `build_input_schema()`, with a recorded exception per module). No field list, no port, no date.

## Alternatives considered
- N/A: a one-sentence documentation edit.

## Implementation
### Target file
`docs/22_mcp/mcp_07_tool_schema_export_policy.md`

### Procedure
1. Append the sentence to the paragraph under `### Verification`, after the sentence that names `test_mcp_tool_schema_exports.py` and before or after the per-server tests sentence (keep the paragraph's last sentence last).

### Method
- Text to add (English, one sentence): ``tests/mcp_servers/test_input_schema_source.py` scans the tools modules statically and fails an `inputSchema` that is not built through `build_input_schema()`, except where a dated exception record names the module.``

### Details
- Confirm the new test name appears once in the file (AC-5) and that the sentence does not list tool entry fields. Do not edit any other line.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Docs structure and content-policy gates pass |

## Completion criteria
- The Verification paragraph names the check once and does not restate the tool field list (AC-5).

## Out of Scope
- Code and tests; the Tool Entry Contract.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Verification sentence | Completed | 20261223-003426 | 20261223-003426 | Files: docs/22_mcp/mcp_07_tool_schema_export_policy.md (sentence added to the Verification paragraph) |
| 2 | Run the documentation gates | Completed | 20261223-003426 | 20261223-003426 | run_validation_gates.py docs gates pass |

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
- **Requirement ID**: REQ-005 (the Verification paragraph names the inputSchema source check)
- **Source issue**: issues/20261222-100231_mcpconv004_input-schema-source-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221723_mcpconv004_input-schema-source-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-002116
- **Related target files**: `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
