# Declare each server's key and own-config file name in one place

## Priority
Low

## Summary
The server key and the own-config file name are written several times per server. Derive the copies from one declaration.

## Background
`Explicit in code`: entry modules define `*_SERVER_KEY` and `*_OWN_CONFIG_FILE` constants, the `MCPServer` subclass repeats `own_config_file` as a string literal (cicd, git, github, shell and the others), some subclasses also repeat `server_key` as a literal (cicd, git, github, shell, mdq) while file, rag_pipeline and web_search use the constant, and the typed config `load()` methods repeat the file name again. `scripts/mcp_launcher.py::discover_server_metadata` reads class attributes from the syntax tree and skips a server whose `own_config_file` is not a literal.

Verification (2026-12-23, adversarial re-check): Corrected. The duplication is real; one of the two proposed directions is not viable and the scope was incomplete.

- "Module constants refer to the class attribute" is not viable: the constants are used by import-time posture builders, and the class is defined at the end of each module.
- The launcher resolves constants only for `server_name` (`scripts/mcp_launcher.py::_resolve_server_name_literal`). A non-literal `own_config_file` silently drops the server from the registry.
- Further copies not listed before: the typed config modules (`*_models.py`), `mdq/mdq_security_validation.py::MDQ_OWN_CONFIG_FILE` and `mdq/startup_config.py::MDQ_CONFIG_FILE` (two constants in one package), all ten `build_tools_response(...)` key literals, and the `ENTRIES` table in `deploy/build_binaries.sh`.
- `plans/done/20261222-220740_mcpconv001_server-key-declaration.md` chose the constant form for `FileReadMCPServer.server_key` so that the launcher key stays `file-read` (the launcher derives it from `server_name` when the attribute is not a literal). Resolving `server_key` in the launcher would change the pinned keys.
- The `mcpconv008` Plan replaces the `build_tools_response` literal in the file and git servers only; six other literals are not covered by any Plan.

## Problem
The same name can drift between the posture check, the config isolation filter and the config loader.

## Reason for Change
Config isolation depends on these names agreeing. `tests/mcp_servers/test_server_key_declaration.py` checks key against file name on the class only.

## Implementation Intent
Recommended option (decided here): use constants everywhere in Python and teach the launcher to resolve a constant-valued `own_config_file`.

- Declare the config file name once per server in the package's leaf module (`*_models.py`; for mdq, one existing constant), and import it where needed.
- Extend the launcher's existing AST resolver from `server_name` to `own_config_file`. Do not extend it to `server_key`: the name-derived fallback already yields the pinned keys.
- Keep the server key constant where it is and use it in the class body and in `build_tools_response`.
- `deploy/build_binaries.sh` keeps its literal table; `test_entries_table_matches_the_server_classes` already guards it.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_server.py`
- `scripts/mcp_servers/cicd/cicd_models.py`
- `scripts/mcp_servers/git/git_server.py`
- `scripts/mcp_servers/git/git_models.py`
- `scripts/mcp_servers/github/github_server.py`
- `scripts/mcp_servers/github/github_models_config.py`
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/shell/shell_models.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/mdq/mdq_security_validation.py`
- `scripts/mcp_servers/mdq/startup_config.py`
- `scripts/mcp_servers/file/read_server.py`
- `scripts/mcp_servers/file/read_models.py`
- `scripts/mcp_servers/file/write_server.py`
- `scripts/mcp_servers/file/write_models.py`
- `scripts/mcp_servers/file/delete_server.py`
- `scripts/mcp_servers/file/delete_models.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
- `scripts/mcp_servers/web_search/web_search_server.py`
- `scripts/mcp_servers/web_search/web_search_models.py`
- `scripts/mcp_launcher.py`
- `tests/mcp_servers/test_mcp_launcher.py`

## Required Changes
- Extend the launcher resolver to `own_config_file`, with a test for the imported-constant case.
- Replace the duplicated config file name literals (class attribute, `load()`, `section=` arguments, config view) with the package constant.
- Replace the `server_key` class literals and the remaining `build_tools_response` key literals with the key constant.

## Constraints
- Launcher keys pinned by `tests/mcp_servers/test_mcp_launcher.py` must not change.
- Every server must stay discoverable by `mcp_launcher.py`; the launcher must not import server modules (ADR-002 isolation).
- `deploy/build_binaries.sh` keeps a literal per row.

## Acceptance Criteria
- In each server package, the config file name and the server key each appear as one string literal in Python code (docstrings and `server_name` excluded).
- `mcp_launcher.py --list` shows the same keys, and `discover_server_metadata()` returns the same `own_config_file` values as before.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- The annotation step of `/v1/tools` (the `mcpconv008` Plan).
- Renaming config files or keys.
- Changing how the binary launcher table is produced.

## Dependencies
- `plans/20261222-222837_mcpconv008_tool-annotation-helper.md`: land first; it edits `list_tools` in the file and git servers.
- `plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md`: edits `rag_pipeline_models.py`; do not run in parallel.

## Unresolved Questions
N/A: the direction is decided in Implementation Intent (recommended option)

## AI Implementation Instruction
Verify the launcher still parses every server after each edit; a non-literal class attribute silently drops a server.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004347
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/github/github_models_config.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/mdq_security_validation.py`, `scripts/mcp_servers/mdq/startup_config.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/read_models.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/write_models.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/file/delete_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/web_search/web_search_models.py`, `scripts/mcp_launcher.py`, `tests/mcp_servers/test_mcp_launcher.py`
