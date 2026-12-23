---
title: "Transport Error Tracing and Lifecycle Flow"
area: mcp
tags:
  - mcp
  - tracing
  - lifecycle
related:
  - mcp_00_document-guide.md
  - mcp_03_01_dispatch-and-routing.md
  - mcp_03_02_tool-registry.md
  - mcp_03_03_transport-and-health.md
  - mcp_03_05_lifecycle-and-new-server.md
  - mcp_06_06_end-to-end-tool-call-tracing.md
---

# Transport Error Tracing and Lifecycle Flow

## Example Failure Path (Transport Error)

``` text
1-2. Same as the success path in [mcp_03_03](mcp_03_03_transport-and-health.md#example-success-path).

3. MCP server unreachable (timeout / 5xx):
   HttpTransport raises TransportError.

4. Agent:
   Transport error handler records the error for "file_read"
   → stat_transport_errors["file_read"] += 1
   → McpServerHealthRegistry.record_failure("file_read") → state: HEALTHY → DEGRADED

5. ToolCallResult:
   (output=str(error), is_error=True, server_key="file_read", error_type="transport")

6. audit_tool_exec():
    appends one tool_exec event through the audit client to the audit store: task_id of the call, request_id empty, outcome error, error_code transport.
    Note: request_id is empty because no response was received, so the server's request identifier does not exist.

7. Next real tool call to "file_read" (internal dispatch):
   ensure_ready() attempts recovery (subprocess mode only), then dispatch proceeds.
   → if the call succeeds: McpServerHealthRegistry.record_success("file_read") → HALF_OPEN → HEALTHY
   → if it fails again: McpServerHealthRegistry.record_failure("file_read") → DEGRADED → UNAVAILABLE
   No background poller retries this automatically.
```

---

### Difference between Tool Errors and Transport Errors in Tracing

| Field | Tool Error | Transport Error |
|---|---|---|
| `is_error` | `True` | `True` |
| `error_type` | `"tool"` | `"transport"` |
| `request_id` | Set (server responded) | `""` (no response received) |
| `McpServerHealthRegistry` | `record_success()` (server responded) | `record_failure()` (unable to reach server) |
| `stat_tool_errors` | Incremented | No change |
| `stat_transport_errors` | No change | Incremented |

A tool error means the server processed the request but returned an error. A transport error means the agent never received a response from the server. The stored record shape and its correlation fields are defined in [mcp_02_03](mcp_02_03_audit-logging-and-errors.md).

For operational tracing procedures, see [mcp_06 End-to-End Tool Call Tracing](mcp_06_06_end-to-end-tool-call-tracing.md#end-to-end-tool-call-tracing).

---

## Lifecycle Flow

For behavior regarding the startup tool ownership validation, see `mcp_06` Startup Validation Behavior.

``` text
AgentREPL.run()
  → MCP server startup
       → startup_mode="subprocess" (http): start_http_subprocess() + health poll
            stderr → <tempdir>/mcp_server_logs/{server_key}/stderr.log (append mode, mode 0o600)
       → startup_mode="persistent" (http): no lifecycle action needed
       → startup_mode="none": no subprocess spawn, no health check — server is disabled
    → [REPL loop]
    → tool call → ToolExecutor raw execute
         → startup_mode="none" rejects immediately
              with a "disabled" tool error, before health check or transport
             → ensure_ready(server_key):
                  if _shutting_down: return immediately (shutdown guard)
                  if subprocess-mode and not running: start() [auto-restart on demand]
    → finally: lifecycle.shutdown_all()
             sets _shutting_down=True (blocks further start/restart calls)
           + close stderr log file handles
           + AsyncClient.close()
```

`_ServerLifecycleRouter._shutting_down` protects `ensure_ready()`, `start_http_subprocess()`, and `restart()`: once `shutdown_all()` is called, `ensure_ready()` and `restart()` log a line and raise a typed suppression error (`EnsureSuppressedError`, `RestartSuppressedError`), `start_http_subprocess()` raises `StartSuppressedError` so a suppressed start is never mistaken for success; none of them delegates to `HttpServerLifecycleManager`. A refusal raised over a live-but-unconfirmed process (`RestartBlockedError`, see the shutdown note below) is a different class: it is not a shutdown suppression. It carries the termination outcome, and the router maps `SIGNAL_NOT_DELIVERED` to that transport state and every other outcome to `EXIT_UNCONFIRMED`, with the usual failed-start cooldown.

### Implementation Note (Stderr Log Files)

The stderr log root is `tempfile.gettempdir()/mcp_server_logs/{server_key}` (`agent/http_lifecycle_stderr_log_manager.py`); the file is created with mode `0o600`, so the log is readable only by the owning process. Rotation is copy-and-truncate: the content is copied to a numbered generation next to the active file and the active file is truncated in place, which keeps the writer fd and `read_tail()` pointing at the same path — a rename would leave the writer fd on the moved inode while the reader looked at the new empty path. A rotation runs when the active file exceeds `max_stderr_log_size_mb` (default 100.0 MB); the configured `max_stderr_log_files` (default 3) is the retention count, and generations older than that count are purged oldest first after each rotation. The size is checked at two points: right after a start opens the log, and at each non-throttled health re-check of a running server. A server that is not called is therefore not rotated until its next check.

### Implementation Note (Double SIGINT Guard)

`HttpServerLifecycleManager.shutdown_all()` (`agent/http_lifecycle.py`) temporarily swaps the signal handler during cleanup: when the shutdown budget is supplied, the guard forwards a subsequent SIGINT to the budget as an interrupt request for the termination step in progress; when no budget is supplied, `_absorb_sigint_during_shutdown()` absorbs subsequent SIGINTs as WARNING logs (since calling `signal.signal()` from outside the main thread would raise a `ValueError`, it continues without guards). This is intended to prevent orphan subprocesses if a user presses Ctrl-C twice while waiting for connections to close. The original handler is restored once cleanup is complete.

### Implementation Note (Shutdown Termination)

During `shutdown_all()`, every HTTP subprocess server is sent SIGTERM at the start and the servers are awaited together, so total shutdown time is bounded by the remaining time of the armed shutdown budget — whose total is `shutdown_deadline_seconds` — rather than the sum over servers; when no budget is supplied, the coordinator's own termination bound is used (`agent/http_lifecycle_shutdown_coordinator.py`). What the deadline shortens is the waiting, never the escalation: SIGTERM is sent to every server, and a server that ignores it is still escalated to SIGKILL. Each server's confirmation window is clamped to the time left. Exit is detected by reaping the child while waiting, so a server that exits promptly on SIGTERM returns immediately. `ProcessTerminator.terminate_with_timeout()` returns a `TerminationOutcome` (`EXITED`, `ALREADY_EXITED`, `SIGNAL_NOT_DELIVERED`, `EXIT_UNCONFIRMED`); only an observed exit counts as stopped, and after SIGKILL the terminator waits a confirmation window before reporting `EXITED`. A server whose exit remains unconfirmed is returned in the unconfirmed list and the shutdown sequence records its step as unconfirmed rather than completed. A failure does not affect the other servers. A start issued after such an unconfirmed failure never reuses the still-tracked process. A later start re-terminates that process and proceeds with a fresh launch only once the prior exit is confirmed; otherwise it raises the startup failure again.

### Implementation Note (Process Ownership)

Each managed HTTP subprocess is owned by exactly one process record (`agent/http_lifecycle_process_record.py`): the process handle, pid, pgid, lifecycle state, last termination outcome, and a failed-start flag. The stderr-log handle is held by the lifecycle manager, not by the record. Nothing is removed before a termination attempt — a record is released only when its exit is confirmed (`EXITED` or `ALREADY_EXITED`), which is also what keeps the same shutdown from being attempted twice. An unconfirmed server keeps its record, and the next `shutdown_all()` re-terminates the retained records under the same budget semantics. The record's lifecycle state moves through `STOPPING` while its termination is in progress and ends in `STOPPED` (confirmed), `EXIT_UNCONFIRMED` (a signal was delivered but the exit was never observed), or `SIGNAL_NOT_DELIVERED` (no signal call succeeded); the two unconfirmed states retain the record and are visible to status surfaces — `/mcp status` reports the server with its termination outcome and a restart-recommended or operator-action-required reason. The error log names the server key, pid and pgid with the manual action (`kill -TERM -<pgid>` when the record has a pgid, `kill -TERM <pid>` when it has none, as after a failed `getpgid()`), and `shutdown_all()` returns the server so the REPL lists it in the shutdown errors. A startup failure whose termination is unconfirmed retains the record flagged as a failed start; the next `start()` re-terminates that process first and launches fresh only on a confirmed exit. `restart()` over a retained record refuses with `RestartBlockedError` instead of starting a second live process.

## Keywords

- mcp
- tool error
- transport error
- lifecycle flow
- health check
- restart
