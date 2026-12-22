# Share the `/v1/tools` annotation helper across the file and git servers

## Priority
Low

## Summary
`_annotate_tool` is defined separately in `file/read_server.py`, `file/write_server.py`, `file/delete_server.py`, and `git/git_server.py`. Each copy adds `server_key`, `enabled`, and `disabled_reason` to a tool entry, and each hardcodes its key as a string literal. Provide one shared helper and use it in these four modules.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Explicit in code`: the three file-server copies are identical in shape (`{**tool, "server_key": <literal>, "enabled": ..., "disabled_reason": ...}`) and differ only in the literal (`"file_read"`, `"file_write"`, `"file_delete"`). The git copy additionally derives `enabled` and `disabled_reason` from `_git_tool_availability(cfg, tool["name"])`.
- `Explicit in code`: each of these servers also passes the same literal to `build_tools_response(..., "<key>", ...)`, which already injects `server_key` into every entry (`scripts/mcp_servers/server.py::build_tools_response`); `docs/22_mcp/mcp_07_tool_schema_export_policy.md` lists `server_key` as "Injected" by `build_tools_response()`.
- `Explicit in code`: the literal keys duplicate the module constants (`FILE_READ_SERVER_KEY`, `FILE_WRITE_SERVER_KEY`, `FILE_DELETE_SERVER_KEY`, `GIT_SERVER_KEY`).
- `Needs confirmation`: whether the per-entry `server_key` set by `_annotate_tool` is redundant with the one `build_tools_response()` adds, or is read before that call. This decides whether the helper keeps the key or only the availability fields.
- `Explicit in code`: the other servers (cicd, github, mdq, rag_pipeline, shell, web_search) express availability in their own way, so this issue does not cover them.

## Problem
Four copies of the same transformation hold the server key as a literal that must match a constant and the value passed to `build_tools_response()`; a change in one place can leave the others stale.

## Reason for Change
A small duplication with a drift risk on a published field. It is a maintainability change with no behavior impact, so Low.

## Implementation Intent
- Add one helper next to `build_tools_response()` in `server.py` (or in `file/common.py` for the three file servers only, if the git difference makes a shared form awkward) that takes the server key and the availability pair.
- Use the module constants, not literals, as the key source.
- Resolve the `Needs confirmation` item first; if `build_tools_response()` already injects the key, remove the per-entry key from the copies instead of sharing it.
- Keep the git availability logic in git; only the final dictionary assembly is shared.

## Target Files or Areas
- `scripts/mcp_servers/file/read_server.py`, `write_server.py`, `delete_server.py`
- `scripts/mcp_servers/git/git_server.py`
- `scripts/mcp_servers/server.py` or `scripts/mcp_servers/file/common.py`
- `tests/mcp_servers/test_tool_schema.py`, `tests/mcp_servers/test_tool_schema_contract.py`, `tests/mcp_servers/file/test_mcp_tools_validation.py`

## Required Changes
- Verify whether the per-entry `server_key` is redundant.
- Add the shared helper or remove the redundant field.
- Replace the four local copies.
- Assert the `/v1/tools` body of each of the four servers is byte-equal before and after (characterization).

## Constraints
- The `/v1/tools` response of every affected server must not change.
- No change to availability semantics.
- The import contract (`.importlinter`) must hold.

## Acceptance Criteria
- No local `_annotate_tool` remains in the four modules.
- The `/v1/tools` JSON of each of the four servers is identical to the pre-change output for the same configuration, in both the enabled and the disabled-reason cases.
- No string literal duplicating a `*_SERVER_KEY` constant remains in the touched `list_tools` functions.

## Testing Expectations
- Characterization test of each server's `/v1/tools` body (enabled and disabled).
- Existing tool schema and discovery tests, ruff, mypy, import-linter.

## Documentation Impact
Not required, unless `mcp_07` describes where `server_key` is attached; then correct that sentence.

## Out of Scope
- The other six servers' tools endpoints.
- `_build_security_posture` (nine different bodies) and `list_tools` beyond the annotation step.
- Audit emission (see issues/20261222-100234_mcpconv007_file-audit-single-boundary.md).

## Dependencies
- Related: issues/20261222-100234_mcpconv007_file-audit-single-boundary.md edits the same two file-server modules. No ordering requirement.

## Unresolved Questions
- Needs confirmation: redundancy of the per-entry `server_key` (see Background).

## AI Implementation Instruction
- Capture each server's `/v1/tools` body before editing and compare after.
- Touch only the annotation step of `list_tools`.
- Stop and report if the discovery test for any server changes.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100235
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/server.py`
