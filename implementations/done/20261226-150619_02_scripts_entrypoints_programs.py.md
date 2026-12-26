## Goal
Create the program table and runner for `agent`, `eventbus`, and the ten `mcp_<server>` names with the behavior of today's generated launchers (`REQ-001`: same behavior per program name).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/entrypoints/programs.py` and its companion test `tests/entrypoints/test_entrypoints_programs.py`.

## Assumptions
- The behavior to reproduce is the text that gen_launcher of `deploy/build_binaries.sh` writes (agent: `from agent.repl import main`, then `main()`; MCP: `ConfigLoader.restrict_to(<cfg>)`, then `from <module> import <Class>`, then `<Class>().run_http()`) and the launcher heredoc of `deploy/build_eventbus_binary.sh` (`from eventbus.app import _main`, then `_main()`). Each launcher ignores the return value and the process exits 0 unless the target raises.
- The ten rows of `ENTRIES` in `deploy/build_binaries.sh` equal the server inventory of `tests/mcp_servers/_server_inventory.py` (`discovered_servers()`: module, class name, own config file); the test checks both.

## Design decisions
- The table maps a program name to a frozen dataclass `ProgramEntry` (new) with the dotted module, the attribute to call (a function, or a server class), and the config file to restrict to (`None` for `agent` and `eventbus`). Holding dotted names keeps every target unimported until it runs (Plan Design D2).
- `run_program` (new) takes the program name and the argument list, sets `sys.argv` to `[program, *args]`, calls `ConfigLoader.restrict_to(config)` first when the entry has a config, then imports the module with `importlib.import_module`, then calls the function or `cls().run_http()`; it returns 0. An exception from the target propagates (Plan Design D4).
- A function `import_targets` (new) returns the dotted modules of the table, in table order, for the import check of `scripts/entrypoints/dispatch.py`.

## Alternatives considered
- Import every target at module load: rejected, a process would load all servers and the config restriction must precede the server import (Plan Design D2).
- Derive the MCP rows at run time from `scripts/mcp_launcher.py` `discover_server_metadata()`: rejected, it parses source files with `ast`, and the compiled modules ship no source; the test compares the literal table with that inventory instead.

## Implementation
### Target file
`scripts/entrypoints/programs.py` (new)

### Procedure
1. Write the module docstring (`scripts/entrypoints/programs.py — <description>`), `from __future__ import annotations`, and the imports `importlib`, `sys`, `dataclasses.dataclass`, `collections.abc.Sequence`, and `typing.Final`.
2. Define `ProgramEntry` (new) as `@dataclass(frozen=True, slots=True)` with fields `module: str`, `attr: str`, `config: str | None = None`, and `server: bool = False`.
3. Define `PROGRAMS` (new), a `Final` dict from program name to `ProgramEntry` (new), with 12 rows: `agent` -> `agent.repl` / `main`; `eventbus` -> `eventbus.app` / `_main`; and one row per `ENTRIES` row of `deploy/build_binaries.sh` with `server=True`, for example `mcp_shell` -> `mcp_servers.shell.shell_server` / `ShellMCPServer` / `shell_mcp_server.toml`.
4. Define `run_program` (new) with the signature `(program: str, args: Sequence[str]) -> int`, following the order in Design decisions; a name missing from `PROGRAMS` (new) raises `KeyError` (the caller in `scripts/entrypoints/dispatch.py` checks membership first).
5. Define `import_targets` (new) returning `tuple(entry.module for entry in PROGRAMS.values())`.

### Method
- Import `ConfigLoader` from `shared.config_loader` inside `run_program` (new), not at module level, so importing `entrypoints.programs` loads no other first-party package.
- Use `getattr(module, entry.attr)` for the target; for a server entry call `target().run_http()`.

### Details
- The ten rows, copied from `ENTRIES` (`deploy/build_binaries.sh`): `mcp_shell`, `mcp_git`, `mcp_web_search`, `mcp_file_delete`, `mcp_file_write`, `mcp_file_read`, `mcp_github`, `mcp_cicd`, `mcp_rag_pipeline`, `mcp_mdq`, each with the module, class, and `<key>_mcp_server.toml` of its row.
- No logging: the targets set up their own logging, as with the generated launchers.

### Companion test files
- `tests/entrypoints/test_entrypoints_programs.py` (new)
  - Procedure: assert `PROGRAMS` (new) equals the `AGENT_ENTRY` and `ENTRIES` rows parsed from `deploy/build_binaries.sh`, the `eventbus.app` / `_main` pair of `deploy/build_eventbus_binary.sh`, the inventory of `tests/mcp_servers/_server_inventory.py` (`discovered_servers()`, name `mcp_` + `config_key(meta)`), and the `/opt/llm/bin/mcp_<server>` commands of `config/agent.toml`; run one MCP entry with `ConfigLoader.restrict_to`, `importlib.import_module`, and the server class replaced by recorders (`monkeypatch`) and assert the order restrict, import, `run_http`, the config name, the return value 0, and `sys.argv == ["mcp_shell", "--x"]`; run `agent` and `eventbus` with their targets replaced and assert no restrict call; assert an exception from a target propagates.
  - Validation: `uv run pytest tests/entrypoints/test_entrypoints_programs.py -q`.

## Compatibility considerations
- Same order and arguments as the generated launchers; `sys.argv[0]` becomes the program name instead of the binary path, which no target reads (`rg -n "argv" scripts/agent/repl.py scripts/eventbus/app.py` found no use).

## Security considerations
- The config restriction runs before the server import, as `tests/mcp_servers/test_config_isolation_import.py` requires of the generated launcher; the companion test pins the order for the table.

## Rollback considerations
N/A: revert the commit; nothing imports the module before binmod002.

## Validation plan
- `uv run pytest tests/entrypoints/test_entrypoints_programs.py -q`.
- `uv run ruff format --check scripts/entrypoints tests/entrypoints`, `uv run ruff check scripts/entrypoints tests/entrypoints`.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py`.

## Completion criteria
- `PROGRAMS` (new) holds exactly the 12 program names, the companion tests pass, and ruff and mypy report nothing.

## Out of Scope
- `llmctl`, which has its own table in `scripts/entrypoints/llmctl.py`.

- The onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` stay unchanged (Plan Scope).
- The launcher stub, the runtime venv, artifact placement, and freshness of the deployed set belong to binmod002 and binmod003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `ProgramEntry` (new), `PROGRAMS` (new), `run_program` (new), and `import_targets` (new) | Completed | 20261226-171136 | 20261226-171136 |  |
| 2 | Write the companion tests in `tests/entrypoints/test_entrypoints_programs.py` | Completed | 20261226-171136 | 20261226-171136 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-171136 | 20261226-171136 |  |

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
- **Requirement ID**: `REQ-001` (same behavior per program name)
- **Source issue**: issues/20261226-134900_binmod001_build-extension-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-141259_binmod001_build-extension-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150619
- **Related target files**: `scripts/entrypoints/programs.py`, `tests/entrypoints/test_entrypoints_programs.py`
