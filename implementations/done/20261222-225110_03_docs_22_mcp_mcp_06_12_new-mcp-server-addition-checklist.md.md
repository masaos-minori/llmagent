## Goal
- Add one checklist line that names `server_key` next to `own_config_file`, so the rule the new test enforces is visible to whoever adds a server (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one line in `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`.
- Not in scope: any other line of the file; code.

## Assumptions
- Overlap judgment (`tools/check_plan_target_overlaps.py`): the port agreement Plan and the file-server naming Plan also edit this file. Compatible: they edit the first checklist line and the `[mcp_servers.<key>]` line; this document adds a line after the `own_config_file` line. No ordering is required.
- The rule text matches the test: the key is a non-empty string and the config file is `<key>_mcp_server.toml`; a key declared through a module constant is allowed, a literal is not required.

## Design decisions
- One checklist line, placed directly after the `own_config_file` line, written in the style of its neighbours. It states the rule and names the test as the verification, and carries no file list or port number.

## Alternatives considered
- N/A: a one-line documentation edit.

## Implementation
### Target file
`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

### Procedure
1. Insert the new line after the line that starts `- [ ] Declare \`own_config_file\``.

### Method
- Text to insert (English, same list style):
  `- [ ] Declare \`server_key = <KEY_CONSTANT>\` (the key string, e.g. a module-level constant) within the \`MCPServer\` subclass, and name the config file \`<key>_mcp_server.toml\`; \`tests/mcp_servers/test_server_key_declaration.py\` fails a server whose key is empty or whose config file name does not match`.

### Details
- Confirm the checklist names `server_key` exactly once (AC-5). Do not edit the first line or the `[mcp_servers.<key>]` line.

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
- `server_key` appears once in the checklist, directly after the `own_config_file` line (AC-5), and no other line of the file changed.

## Out of Scope
- The path-pattern line and the port line of the same file (other Plans); code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the `server_key` checklist line | Completed | 20261222-232352 | 20261222-232352 | Files: docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md (line added after own_config_file) |
| 2 | Run the documentation gates | Completed | 20261222-232352 | 20261222-232352 | run_validation_gates.py docs gates pass |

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
- **Requirement ID**: REQ-003 (name the `server_key` rule in the new-server checklist)
- **Source issue**: issues/20261222-100228_mcpconv001_server-key-declaration.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-220740_mcpconv001_server-key-declaration.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-225110
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
