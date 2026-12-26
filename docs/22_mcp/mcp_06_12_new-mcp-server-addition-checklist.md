---
title: "New MCP Server Addition Checklist"
area: mcp
tags:
  - mcp
  - configuration
related:
  - mcp_00_document-guide.md
  - mcp_06_01_configuration-file-inventory.md
---

# New MCP Server Addition Checklist

When adding a new server:

- [ ] Create `scripts/mcp_servers/<dir>/<prefix>_server.py` (inherit from `MCPServer` and route `POST /v1/call_tool` through a module-level dispatch helper)
  - Naming rule: a server lives in a package directory under `scripts/mcp_servers/`, and its entry module's file name ends in `_server.py` and defines the `MCPServer` subclass, because `scripts/mcp_launcher.py` discovers servers by that suffix. `<dir>` is the package directory and `<prefix>` the module name prefix; both are the server name when the directory holds one server (`<prefix>_server.py`, `<prefix>_tools.py`), and a directory that holds several servers (`file/`) names each server's modules by role.
- [ ] Declare `own_config_file = "<key>_mcp_server.toml"` within the `MCPServer` subclass — `run_http()` will automatically call `ConfigLoader.restrict_to(own_config_file)`
- [ ] Declare `server_key` (the key string, for example through a module-level constant) within the `MCPServer` subclass and name the config file `<key>_mcp_server.toml`; `tests/mcp_servers/test_server_key_declaration.py` fails a server whose key is empty or whose config file name does not match
- [ ] Create `config/<key>_mcp_server.toml` and include **all settings required by the server** (including DB paths, external URLs, etc.; do not refer to `agent.toml`)
- [ ] Declare each tool in the server's `/v1/tools` response with an entry that satisfies the Tool Entry Contract of [mcp_07](mcp_07_tool_schema_export_policy.md) (this is what makes it routable and what the LLM sees)
- [ ] Register the tool in the frozenset of `shared/tool_constants.py` (static seed for drift detection, not a routing input)
- [ ] Add the new config file to the copy list in `deploy/deploy.sh`
- [ ] Add the `mcp_<key>` entry to `PROGRAMS` in `scripts/entrypoints/programs.py` (with `server = True` and its config file) and the matching `mcp_<key>` entry to `BINARY_SOURCES` in `tools/manage_binaries.py`; `deploy/build_modules.sh` compiles the `scripts/mcp_servers/` package into the module set, whose stub provides the `/opt/llm/bin/mcp_<key>` program name that `config/agent.toml` launches
- [ ] Add the server to `registry/component_mandatoriness.yaml`; a configured server absent from the registry aborts Agent startup
- [ ] Define `[mcp_servers.<key>]` with `startup_mode = "subprocess"` in `config/agent.toml` — the agent starts the server; `deploy/setup_services.sh` has no per-server step
- [ ] Set `http_port` in the `MCPServer` subclass equal to the port of the `url` in that `[mcp_servers.<key>]` section; `tests/mcp_servers/test_port_agreement.py` fails a server whose two ports differ, a server with no section, or a section with no server
- [ ] Update `routing.md` (repository root) if new documentation is required

---

## Keywords

- configuration
