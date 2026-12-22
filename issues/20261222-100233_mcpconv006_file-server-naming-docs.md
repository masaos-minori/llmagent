# Align the MCP server file-naming rule in the docs with the `file/` layout

## Priority
Low

## Summary
The MCP docs say each server lives at `scripts/mcp_servers/<name>/<name>_server.py` with `<name>_tools.py`. The three file servers share one directory and use `read_server.py`, `write_server.py`, `delete_server.py` and matching `*_tools.py`. Correct the documented rule to state the shared-directory case, without renaming any file.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Documentation only`: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` says to create `scripts/mcp_servers/<name>/<name>_server.py`. `docs/22_mcp/mcp_07_tool_schema_export_policy.md` says tool modules are `scripts/mcp_servers/<server_name>/<server_name>_tools.py`. `skills/mcp-server-add/SKILL.md` repeats the `<name>/<name>_server.py` pattern.
- `Explicit in code`: `scripts/mcp_servers/file/` holds three servers (`FileReadMCPServer`, `FileWriteMCPServer`, `FileDeleteMCPServer`) in `read_server.py`, `write_server.py`, `delete_server.py`, with `read_tools.py`, `write_tools.py`, `delete_tools.py`, `*_models.py`, `*_service.py`, plus shared `common.py`.
- `Explicit in code`: `scripts/mcp_launcher.py` finds servers by the glob `*_server.py` anywhere under `scripts/mcp_servers`, so it depends on the suffix and not on the directory name. The module paths are also fixed in `deploy/build_binaries.sh` `ENTRIES`.
- `Explicit in code`: github has `tools_*.py` files beside `github_tools.py`, and `mdq` carries a `__main__.py`; neither is mentioned by the rule.

## Problem
A reader following the documented rule would not find or create the file servers' modules where the docs say, and the rule does not say what holds when one directory carries several servers.

## Reason for Change
The mismatch is documentation only, with no code impact, and renaming files would break `build_binaries.sh`, tests, and imports for no behavior gain. It is not time-sensitive.

## Implementation Intent
- State the rule that the code actually follows: a server lives in a package directory under `scripts/mcp_servers/`, its entry module name ends in `_server.py` (the launcher depends on this), and when one directory holds several servers each uses `<role>_server.py` and `<role>_tools.py`.
- Describe the boundary (what the launcher and build depend on), not the file inventory.

## Target Files or Areas
- `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
- `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
- `skills/mcp-server-add/SKILL.md` and its `workflow.md` (only where they repeat the pattern)

## Required Changes
- Reword the one path pattern in each of the three documents.
- Name the `*_server.py` suffix as the launcher-relevant part.

## Constraints
- English only for `docs/`; follow the `skills/` revision rule for skill files (`routing.md` Documentation row exception).
- Do not add a file tree or per-file description (`skills/DESIGN.md` "Docs content policy — remove").

## Acceptance Criteria
- The three documents no longer state a path the `file/` servers do not follow.
- The `*_server.py` suffix dependency is stated once, with a reference to the launcher.
- `uv run python tools/run_validation_gates.py` passes, including the docs content-policy check.

## Testing Expectations
Not required: documentation-only change. Run the selected documentation gates.

## Documentation Impact
Yes: the three documents above. The fact to record is the naming boundary the launcher and build depend on.

## Out of Scope
- Renaming any file or directory.
- Splitting `file/` into three packages.
- The `server_key` and port checklist lines (see the related issues).

## Dependencies
- Related, same checklist file: issues/20261222-100228_mcpconv001_server-key-declaration.md and issues/20261222-100230_mcpconv003_port-agreement-check.md each add one checklist line. No ordering requirement.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
- Edit only the sentences that state the path pattern.
- Do not restate the launcher logic; link to the source.
- Do not touch code.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100233
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `skills/mcp-server-add/SKILL.md`
