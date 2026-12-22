# Check that each server's `http_port` matches its URL in `config/agent.toml`

## Priority
Medium

## Summary
Each MCP server declares `http_port` in code, and the Agent reaches it through the URL in `[mcp_servers.<key>]` of `config/agent.toml`. Add a check that the two agree for every server.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Explicit in code`: every server subclass sets `http_port` as an integer literal (`scripts/mcp_servers/*/*_server.py`), and `config/agent.toml` carries a `url = "http://127.0.0.1:<port>"` per `[mcp_servers.<key>]` section.
- `Operationally observed` (by comparison on 2026-12-22): the ten code ports and the ten `agent.toml` URL ports match today.
- `Strongly implied by code`: no test compares them. A search of `tests/` and `tools/` for `http_port` found launcher unit tests with synthetic ports, base-class tests with dummy ports, and `tests/mcp_servers/test_mcp_launcher.py` asserting one real value (`shell`: 8009). No all-server comparison was found. This is a grep-based result, so it is `Needs confirmation` that no such check exists under another name.
- `Documentation only`: `docs/22_mcp/mcp_01_system_overview.md` and `skills/mcp-server-add/SKILL.md` say ports are set in `config/agent.toml` and must not be repeated in docs. The skill derives the new port from `agent.toml` but the server code needs the same number.

## Problem
The port exists in two places. A mismatch makes the server unreachable for the Agent, and the failure appears at runtime as a dispatch error, not as a test or startup failure.

## Reason for Change
Each new server adds a second copy of the number, and the checklist does not name this step. It is operational risk without evidence of a current mismatch, so it is not time-sensitive.

## Implementation Intent
- Add one check that, for every server found by `mcp_launcher.discover_server_metadata()`, compares the `http_port` it discovers with the port of the matching `[mcp_servers.<key>]` URL in `config/agent.toml`.
- The key mapping between the launcher key (hyphenated) and the `agent.toml` section name (underscored) is part of the design and must be explicit, not a string replace that could hide a missing server.
- Report a server with no `agent.toml` section and a section with no server as separate findings.

## Target Files or Areas
- `tests/mcp_servers/` (new test) or `tools/` (new checker); decided in the Plan
- `config/agent.toml` (read only)
- `scripts/mcp_launcher.py` (read only)

## Required Changes
- Implement the comparison with an explicit key mapping.
- Add negative tests for a mismatched port, a server without a section, and a section without a server.

## Constraints
- Read `config/agent.toml` as the repository file; do not require `/opt/llm`.
- No port number is written into any `docs/*.md` (`skills/DESIGN.md` Docs content policy).
- No change to any port value.

## Acceptance Criteria
- The check passes on the current tree.
- It fails for each negative case.
- It names the server and both ports in the failure message.

## Testing Expectations
- Unit tests for the three negative cases using a synthetic `agent.toml` and a synthetic server file.
- If implemented as a tool: the usual tool rules in `rules/pipeline.md` "Adding a new tool", including the `tools/TOOL_DESCRIPTIONS.md` row.

## Documentation Impact
Yes, small: add the check to `mcp_06_12` (the new-server checklist) as the verification of the port step, without stating any port number.

## Out of Scope
- Moving the port into one configuration source.
- Checking host or scheme, or reachability.
- LLM endpoint agreement (`tests/mcp_servers/test_llm_endpoint_agreement.py` covers a different pair).

## Dependencies
- Related: issues/20261222-100229_mcpconv002_server-inventory-source.md (the inventory helper can supply the server list if it lands first). Related, same checklist file: issues/20261222-100228_mcpconv001_server-key-declaration.md, issues/20261222-100233_mcpconv006_file-server-naming-docs.md.

## Unresolved Questions
- Needs confirmation: that no existing check already compares the two (search under other names, for example in `tests/agent/test_startup.py` or `tools/`). Stop and report if one exists.
- Decision needed: test or tool. A tool is runnable by the Agent without pytest; a test is simpler. The Plan decides.

## AI Implementation Instruction
- Do not edit `config/agent.toml` or any server module.
- Make the key mapping an explicit table or a documented rule with a test, not an implicit transform.
- Stop and report if a server has no unambiguous `agent.toml` section.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100230
- **Related target files**: `config/agent.toml`, `scripts/mcp_launcher.py`, `tests/mcp_servers/test_mcp_launcher.py`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
