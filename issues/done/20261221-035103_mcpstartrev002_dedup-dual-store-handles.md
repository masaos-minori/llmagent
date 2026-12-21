# Give each MCP server process one dedup store handle

## Priority
Medium

## Summary

`run_http` bootstraps two independent dedup store connections per server process — `dispatch.configure_dedup` and `control_api.configure_control` each call `open_dedup_store` against the same `db_path` — and nothing ever closes them: no `atexit` or shutdown hook calls `DedupStore.close()`. Steady state is two write-capable SQLite connections per server (twenty across the ten servers) on one shared file.

## Background

`scripts/mcp_servers/server.py` `run_http` calls `configure_dedup(dedup_cfg)` and then `configure_control(control_token, dedup_cfg, self.server_name)`. `scripts/mcp_servers/dispatch.py` `configure_dedup` runs `_dedup_store = open_dedup_store(store_config)`; `scripts/mcp_servers/control_api.py` `configure_control` runs `_control_store = open_dedup_store(dedup_config)`. `scripts/shared/mcp_dedup.py` documents `open_dedup_store` as "no cache"; each `DedupStore` opens its own `sqlite3.connect` with `busy_timeout`, `synchronous = NORMAL`, and `PRAGMA journal_mode = WAL`. `db_path = "/opt/llm/db/mcp_dedup.sqlite"` is identical in every `config/*_mcp_server.toml`, and `/opt/llm/.env` defines `MCP_<key>_CONTROL_TOKEN` for all ten servers, so the control handle is opened in production. An instrumented launcher-equivalent run measured `store_handles=2`. `DedupStore.close()` exists; `rg` finds no `atexit` or close hook in `scripts/mcp_servers/`. Within one process, control-plane reads (`created_epoch_for`) and dispatcher `BEGIN IMMEDIATE` writes run on different connections.

## Problem

A doubled connection and WAL footprint on a single shared store file with no documented isolation benefit; cross-connection visibility between the control plane and the dispatcher inside the same process; graceful shutdown leaves WAL checkpointing to interpreter finalization instead of an explicit close.

## Reason for Change

mcpdl003/mcpdl004 established the eager dedup bootstrap and the dedicated control token, but never recorded a second store connection as an intended boundary; single-connection-per-process is the default posture elsewhere in the repository.

## Implementation Intent

Either inject the dispatcher's store handle into `configure_control` (one handle per process; state the rule in `created_epoch_for`'s docstring), or keep two handles deliberately and add one shutdown hook registered by `run_http` that closes both. Record the choice.

## Target Files or Areas

- `scripts/mcp_servers/server.py` (`run_http` bootstrap)
- `scripts/mcp_servers/control_api.py` (`configure_control`, `created_epoch_for`)
- `scripts/mcp_servers/dispatch.py` (`configure_dedup`)
- `scripts/shared/mcp_dedup.py` (`close`, reference)
- `tests/mcp_servers/test_call_state_api.py`

## Required Changes

- The chosen shape is implemented: either one handle passed through, or both handles closed on shutdown.
- A test asserts the chosen invariant (single handle, or close called on both).

## Constraints

- Control-plane and dispatcher semantics (dedicated control token, endpoint behavior) unchanged.
- Store initialization side effects and ordering relative to the posture gate belong to issues/20261221-035104_mcpstartrev003_store-init-before-gate.md; do not reorder bootstrap here.

## Acceptance Criteria

- An instrumented launch shows either one store connection or two closed handles at shutdown.

## Testing Expectations

Targeted pytest on `tests/mcp_servers/test_call_state_api.py` plus a handle-count/shutdown test. No full-suite run.

## Documentation Impact

If `docs/22_mcp` describes the dedup store's process footprint, confirm the sentence matches the chosen shape.

## Out of Scope

`DedupStore` classification/lease semantics; the config files' `db_path` values; cross-process lease contention beyond connection count.

## Dependencies

- `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` (landed) — the eager bootstrap that introduced the second handle.
- `issues/done/20261107-132027_mcpstartup002_dedup-init-fail-open.md` (landed) — this issue is a consequence of that fix, not the same defect.

## Unresolved Questions

- Whether the second handle was an intended tool-plane/control-plane isolation boundary: `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` specifies a dedicated control token but no second store connection (`Needs confirmation`, owner decision recorded by this issue).

## AI Implementation Instruction

Handle-injection route by default (smaller blast radius); the shutdown-hook route only if the owner records isolation as intended.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-035103
- **Related target files**: `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/dispatch.py`, `scripts/shared/mcp_dedup.py`
