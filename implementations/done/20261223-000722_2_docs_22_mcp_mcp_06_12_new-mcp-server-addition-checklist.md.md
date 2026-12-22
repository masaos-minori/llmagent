## Goal
- Add one checklist line to the port step that names the port agreement test as its verification, with no port number (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one line in `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`.
- Not in scope: any other line of the file; code.

## Assumptions
- Overlap judgment: the `server_key` line (mcpconv001, merged) sits after the `own_config_file` line, and the file-server naming Plan (mcpconv006) also edits this file; this document adds a line after the `[mcp_servers.<key>]` line. The lines are separate; no ordering is required.
- The port wording rule of `skills/mcp-server-add/SKILL.md:36-38` is respected: the line states the rule and names the test, and carries no port number.

## Design decisions
- One checklist line placed directly after the `- [ ] Define \`[mcp_servers.<key>]\`` line, in the style of its neighbours.

## Alternatives considered
- N/A: a one-line documentation edit.

## Implementation
### Target file
`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

### Procedure
1. Insert the new line after the line that starts `- [ ] Define \`[mcp_servers.<key>]\``.

### Method
- Text to insert (English, same list style):
  `- [ ] Set \`http_port\` in the \`MCPServer\` subclass equal to the port of the \`url\` in that \`[mcp_servers.<key>]\` section; \`tests/mcp_servers/test_port_agreement.py\` fails a server whose two ports differ, a server with no section, or a section with no server`.

### Details
- Confirm the checklist names `tests/mcp_servers/test_port_agreement.py` exactly once (AC-5), and that no digit sequence resembling a port number is added. Do not edit any other line.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Docs structure and content-policy gates pass |

## Completion criteria
- The checklist names the check once, in the port step, and no port number appears in the change (AC-5).

## Out of Scope
- The `server_key` line (mcpconv001) and the path-pattern line (mcpconv006); code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the port-step checklist line | Completed | 20261223-001909 | 20261223-001909 | Files: docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md (line added after the mcp_servers key line) |
| 2 | Run the documentation gates | Completed | 20261223-001909 | 20261223-001909 | run_validation_gates.py docs gates pass |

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
- **Requirement ID**: REQ-005 (name the port agreement test in the new-server checklist)
- **Source issue**: issues/20261222-100230_mcpconv003_port-agreement-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221500_mcpconv003_port-agreement-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-000722
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
