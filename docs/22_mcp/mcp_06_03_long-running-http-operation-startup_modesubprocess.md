---
title: "Long-Running HTTP Operation (startup_mode=subprocess)"
area: mcp
tags:
  - mcp
  - startup-modes
  - subprocess
related:
  - mcp_06_01_configuration-file-inventory.md
  - mcp_06_09_startup-validation-behavior-tool_definitions_strict.md
---
# Long-Running HTTP Operation (startup_mode=subprocess)

At startup, the Agent starts uvicorn and polls `/health` periodically until `startup_timeout_sec` is reached. If the health check never succeeds, a `RuntimeError` is raised.

On failure, `McpServerStarter` (`scripts/agent/startup_mcp_starter.py`) retries once after a fixed delay (`RETRY_DELAY_SEC`, via `agent/shared/retry_helper.py::retry_once_with_delay()`). If the second attempt also fails, an error with the `[fatal]` prefix is raised and startup is aborted. This applies to every subprocess server regardless of `required` (ADR-004 Exceptions; the spawn and post-start health-check paths in `McpServerStarter` do not read `required`). (Explicit in code — `scripts/agent/startup_mcp_starter.py::McpServerStarter.start_servers`).

The runtime failure cooldown, which throttles automatic restarts after a failed start, does not apply to this startup retry: the second attempt is a genuine launch attempt. A start that is suppressed because shutdown has begun ends startup as an interrupted start and is not retried.

Spawn validates the configured command before launch. A validation or process-group failure releases the stderr handle and terminates any spawned process before the error propagates, so a failed attempt leaves no tracked entry behind (Explicit in code — `scripts/agent/http_lifecycle_subprocess_launcher.py::SubprocessLauncher.create_and_validate_proc`).

The `required` flag takes effect later, at live `/v1/tools` discovery (`scripts/agent/services/mcp_tool_discovery.py`): an unreachable `required=true` server is FATAL, while an unreachable `required=false` server is a WARNING, is disabled, and startup continues (see [mcp_06_09](mcp_06_09_startup-validation-behavior-tool_definitions_strict.md)). `McpServerConfig` rejects `required = false` for a subprocess server at config load (`scripts/shared/mcp_config.py`), so the start phase never meets a non-required subprocess server and the rule above applies to HTTP-mode servers only. A tool-definition mismatch or routing drift on a reachable server is always FATAL with no toggle (see [mcp_06_09](mcp_06_09_startup-validation-behavior-tool_definitions_strict.md#startup-validation-behavior)).

---

## Keywords

- configuration
