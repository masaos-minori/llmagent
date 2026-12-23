# Wire MCP server stderr log rotation or remove its settings

## Priority
Medium

## Summary
`StderrLogManager.rotate_log` has no production caller, so the configured stderr size and generation limits are never applied. Decide between wiring rotation and removing it, then make code, settings, and documentation agree.

## Background
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` states that a rotation runs when the active file exceeds `max_stderr_log_size_mb` and that old generations are purged. `plans/done/20261126-210258_cliplc009_redaction-stderr-diagnostics.md` recorded that no production caller existed and implemented copy-and-truncate and purge without adding one.
Verification (2026-12-23, adversarial re-check): Corrected. Zero production callers of rotate_log() is confirmed across scripts/, tests/, deploy/ and config/. All 10 MCP servers in config/agent.toml use startup_mode=subprocess, so the path applies to all of them. Missed by the original issue: (1) plans/done/20261126-210258_cliplc009 design D2 already rejected rotate-only-on-restart because long-running subprocesses would grow unbounded, and D6 / REQ-006 require the configured limits to be applied, so removing the feature contradicts an approved design and a spawn-only trigger does not satisfy it; (2) StderrLogManager is one instance shared by all servers, max_log_files is instance-level while the limits are per server; (3) the generation counter lives in memory and is dropped by forget() (every stop or restart), so once wired, a later rotation restarts at .1, overwrites an existing generation, and purge-by-lowest-number can delete newer files. Priority lowered from High: unbounded temp-dir growth, no immediate functional failure.

## Problem
`Explicit in code`, by `rg`: `rotate_log` is referenced only by its own module and `tests/agent/test_http_lifecycle_stderr_log_manager.py`. `McpServerConfig.max_stderr_log_size_mb` and `max_stderr_log_files` are validated but not passed to `StderrLogManager`, which `HttpServerLifecycleManager` constructs with no arguments.

## Reason for Change
Server stderr files grow without bound while the documentation and settings say they are limited.

## Implementation Intent
Wire rotation (the approved design). Apply the per-server limits with a trigger that also fires while a server keeps running (the throttled health re-check path, `verify_running_async`, is a candidate). Make generation numbering survive `forget()` and an agent restart, for example by deriving the next number from the files on disk. Removing the feature needs the owner's decision because it reverses cliplc009 REQ-006.

## Target Files or Areas
- scripts/agent/http_lifecycle_stderr_log_manager.py
- scripts/agent/http_lifecycle.py
- scripts/agent/http_lifecycle_subprocess_launcher.py
- docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md

## Required Changes
- Call rotation from production code, after `open_log()` has registered the path, with the server's configured size limit and retention count (plain values; no MCP server config import in the log manager).
- Make the retention count per server or per call, not instance-wide.
- Do not overwrite existing generations after `forget()` or an agent restart; purge the oldest first.
- Correct the documentation to the trigger actually implemented.

## Constraints
The writer file descriptor and `read_tail()` must keep pointing at the active file. Rotation must not block the event loop noticeably for a large file.

## Acceptance Criteria
- A production code path rotates a log that exceeds the configured limit.
- Configured per-server size and retention limits, not only module defaults, take effect.
- A server that keeps running is rotated without a restart.
- Rotation after a server restart keeps the newest generations.
- Documentation states the real trigger.

## Testing Expectations
Add a test through `HttpServerLifecycleManager`, not only the log manager. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Required: stderr rotation behavior in the MCP lifecycle document.

## Out of Scope
Log format, redaction, and file location changes.

## Dependencies
startref006 (duplicate stderr tracking) touches the same files; do this issue first.

## Unresolved Questions
The exact during-run trigger and its interval are `Needs confirmation` from the owner.

## AI Implementation Instruction
Stop and ask before removing the settings. Keep file mode and directory layout unchanged.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002422
- **Related target files**: scripts/agent/http_lifecycle_stderr_log_manager.py, scripts/agent/http_lifecycle.py, scripts/agent/http_lifecycle_subprocess_launcher.py, docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md
