---
title: "Agent CLI and Commands - Slash Commands: Session, MCP, Config/Stats"
area: agent
tags:
  - agent
  - cli
  - slash-commands
related:
  - agent_00_document-guide.md
  - agent_07_01_cli-and-commands-cli-reference.md
  - agent_07_02_cli-and-commands-cliview.md
  - agent_07_03_cli-and-commands-command-registry.md
  - agent_07_04_cli-and-commands-purpose.md
  - agent_07_05_cli-and-commands-repl-io.md
  - agent_07_06_cli-and-commands-hot-reload.md
  - agent_07_08_cli-and-commands-slash-commands-context-plan.md
  - agent_07_09_cli-and-commands-slash-commands-workflow-debug.md
  - agent_07_10_cli-and-commands-slash-commands-memory-other.md
  - agent_04_03_state-and-persistence-platform-databases.md
  - agent_01_system-overview.md
---

# Agent CLI and Commands

- System Overview → [agent_01_system-overview.md](agent_01_system-overview.md)

## Purpose

Documents the purpose and side effects of slash commands in the Session, MCP, and Config/Stats categories.

## Design Intent

### Session Category

A group of commands for session management and history operations.

`/clear [new]` resets the in-memory conversation history to the system prompt and zeroes the session statistics. It does not delete persisted messages: the saved session rows and Episodic Memory stay unchanged (`/clear` gives no user-level Episodic deletion semantics), so the cleared messages return when that session is loaded again with `/session load`. `/clear new` does the same and also starts a new DB session through the same atomic transition as `/session load`: it is refused while a turn is running, finalizes the previous session (Episodic Memory generation and diagnostics) before switching, and leaves the previous session intact when the switch fails. The previous session keeps its saved messages.

`/session load <id>` is an atomic session transition. It requires that no turn is running (a request made while one is running is refused with an explicit reason), builds the restored history off to the side, finalizes the previous session (Episodic Memory generation and diagnostics) before switching, and then commits the session id, history, undo boundary, correlation id, and statistics together. If any step fails, the previous session is left exactly as it was. A failed finalization of the previous session warns through the command output when the entry point has a terminal port, and through the log otherwise, because that session's messages are already saved. The result reports four separate counts: messages fetched from the DB, tool rows synthesized for interrupted tool calls, rows dropped by validation, and messages restored into the in-memory conversation history.

`/undo` pops the most recent user+assistant turn from both the history and the DB. Memory and the DB are trimmed from the exact same set of deleted rows; when they had already diverged, `/undo` still converges them — it trims memory to exactly the rows it deletes, and if those rows cannot be matched it reloads memory from the DB and logs the decision. If the DB rows are already deleted and that reload fails, `/undo` reports how many messages were removed and tells the operator to run `/session load <id>` to reload the in-memory conversation history from the saved rows, so the two never diverge silently. Messages that existed when the history was last compressed (automatic, `/compact`, or fallback truncation) cannot be undone; `/undo` then reports that nothing can be undone and changes nothing. The boundary is stored in `sessions.undo_floor_message_id` and survives `/session load`.

#### History and export

| Command | Form | Effect |
|---|---|---|
| `/history` | `/history [n]` | Shows the last `n` user and assistant messages of the in-memory history (default 5), one line each with a truncated preview; tool messages are not shown |
| `/session export` | `/session export [markdown\|md\|json] [--output <file>]` | Exports the current in-memory conversation history |

`/history` accepts `n` in `1..200`; a non-integer, `0`, a negative, or a value above `200` is a usage error that prints nothing, and an empty history is reported as no data; omitting `n` keeps the default of 5. For `/session export`, the format defaults to Markdown (`md` is the permanent short form of `markdown`); `json` writes the message list as indented JSON. The first argument must be one of the accepted formats; the output file is named with `--output <file>`, and a quoted filename keeps its spaces. An unknown format, a positional filename, or more than one output file is a usage error. Without a file the export is written to the terminal; with a file it is written there as UTF-8 and the message count is reported, and a write failure is reported as an export error. The export covers only the history currently held in memory, not a stored session that has not been loaded, and it neither modifies nor deletes any session or memory data.

#### Session DB operation subcommands

`/session` without a subcommand runs `list`. The data subcommands manage session rows directly; the maintenance subcommands operate on the session and RAG databases (see [agent_04_03](agent_04_03_state-and-persistence-platform-databases.md) for the services they call).

| Form | Effect |
|---|---|
| `/session list [n]` | Shows recent sessions with their message count (default 20); `n` accepts `1..200`, and a non-integer, `0`, a negative, or a value above `200` is a usage error |
| `/session load <id>` | Resumes a session by id as an atomic transition (see Session Category); reports the fetched, synthesized, dropped, and restored message counts |
| `/session rename <title>` | Sets the title of the current session |
| `/session delete <id>` | Removes a session by id |
| `/session stats` | Shows session database statistics |
| `/session health` | Shows session database integrity and size |
| `/session checkpoint [PASSIVE\|FULL\|RESTART\|TRUNCATE]` | Runs a WAL checkpoint; without a mode the configured mode is used |
| `/session vacuum` | Rebuilds the session database file |
| `/session purge [--max-sessions <n>] [--max-age-days <n>]` | Purges old sessions; `--max-sessions` accepts an integer `>= 1` (a bare flag, `0`, a negative, or a non-integer is an error), `--max-age-days` accepts an integer `>= 0` (`0` keeps its documented "disabled" meaning; a negative or non-integer is an error), an invalid argument is rejected with the usage line before any job is recorded so no job record and no approval prompt appear for it, and an absent flag uses the retention default; the session currently active in the agent is never removed — when a purge would have deleted it, the job report's `kept_active_session` line carries that id and the kept session count may exceed `--max-sessions` by one |
| `/session recover [backup_path]` | Checks integrity and restores the whole Session DB from a verified backup when corruption is found; Episodic Memory returns with it, while Repository Context is reloaded from the configured files and is not restored from the backup |
| `/session retention` | Runs the Episodic retention policy as a maintenance job at the confirm approval level; takes no arguments and reports the job id and the terminal state recorded for the run |
| `/session rag-consistency` | Checks the consistency of the RAG database |
| `/session rag-rebuild-fts` | Rebuilds `chunks_fts` from `chunks` |
| `/session rag-prune-vec` | Removes the `chunks_vec` rows that have no matching `chunks` row; vector rows cannot be regenerated, so the command prunes and does not rebuild |
| `/session rag-recover [backup_path]` | Checks integrity of `rag.sqlite` and restores it from a verified backup when it is corrupt; asks for confirmation. Stop `rag-pipeline-mcp` and ingestion first. |

#### Long-running and off-loop subcommands

The maintenance, export, and RAG subcommands — `/session stats`, `/session health`, `/session checkpoint`, `/session vacuum`, `/session purge`, `/session recover`, `/session retention`, `/session rag-consistency`, `/session rag-rebuild-fts`, `/session rag-prune-vec`, `/session rag-recover`, and `/session export` — open their own SQLite connection and run **outside the event loop** through `asyncio.to_thread` (maintenance and RAG subcommands run as jobs of `MaintenanceJobRunner`; `/session export` is offloaded directly by `_cmd_session`), so they may take seconds while the REPL stays responsive. A shutdown request does not interrupt an in-progress storage call: the call runs to completion, and process shutdown joins the worker thread until it finishes. This is the behavior the offload produces; a maintenance run is recorded as a job, so a `COOPERATIVE` job is interrupted at the next progress callback once its cancellation event is set, and a `NOT_CANCELABLE` operation is refused with a stated reason. The `is_async` contract that makes this dispatch safe is documented in [agent_07_03](agent_07_03_cli-and-commands-command-registry.md), and `tests/agent/commands/test_command_blocking_offload.py` guards both the loop responsiveness and the completion semantics.

#### Job records

Maintenance runs are recorded as jobs by `MaintenanceJobRegistry` (see [agent_04_03](agent_04_03_state-and-persistence-platform-databases.md)). `/jobs` reports the records; it changes nothing itself.

| Command | Form | Effect |
|---|---|---|
| `/jobs` | `/jobs` | Lists the runs currently recorded as running, one line per job with its id, operation, target store and state; reports that there are none when nothing is running |
| `/jobs status <id>` | `/jobs status <id>` | Shows one recorded job: its operation, target store, recorded approval level and cancelability, state, progress, and outcome |
| `/jobs cancel <id>` | `/jobs cancel <id>` | Requests the interruption of a declared-cancellable job; the run reaches `cancelled` at its next progress callback, so the request is reported as pending until then |

The values come from the job record, not from the command: the approval level is a property of the operation decided at registration, and a `not_cancelable` job states the reason the registry recorded for the refusal instead of appearing to hang. A job id that is not in the registry is reported as unknown, and a `cancel` request for a job already in a terminal state is refused. Cancellation semantics and the verified results are covered with the job framework itself in the maintenance sections.

### Session and Memory Separation

`/session load`, `/session delete`, `/session export`, and `/session purge` operate on conversation sessions and messages only. They never delete or restore Episodic Memory, and neither do `/clear` and `/undo`: none of them gives user-level Episodic deletion semantics. Episodic Memory has no user-facing delete, prune, or rebuild; it is restored only with a full Session DB restore from a verified backup (see [agent_09_01](agent_09_01_data-layer-session-db.md)). Repository Context is not part of the Session DB and is reloaded from the configured files.

### MCP Category

`/mcp` / `/mcp status` provides a health view of the **currently running** MCP server settings; it is not a preview of pending `/reload` changes.

`/mcp tools` prints the RuntimeToolRegistry diagnostics table.

The output of `/mcp status` includes a list of servers, a list of servers in DEGRADED/UNAVAILABLE states, and serialization event statistics.

### Config / Stats Category

A group of commands for displaying and monitoring configuration files.

| Command | Form | Effect |
|---|---|---|
| `/config` | `/config` | Shows the current configuration and the configuration file paths; changes nothing |
| `/stats` | `/stats` | Shows session statistics (turns, tool calls, error counts); changes nothing. It also reports Repository Context and Episodic Memory aggregate state, never individual Episodic contents, IDs, secrets, or personal information |
| `/reload` | `/reload` | Reloads `config/agent.toml`, applies the runtime-configurable parameters, and updates `ctx.cfg` to synchronize with services; it also reloads Repository Context as an atomic snapshot (see [agent_07_06](agent_07_06_cli-and-commands-hot-reload.md)) |

None of these commands takes a subcommand or argument.

## Responsibility Boundary

- **Session**: Lifecycle management of sessions and history
- **MCP**: Health and tool list of MCP servers
- **Config/Stats**: Displaying configuration and metrics

## Keywords

- slash command reference
- session category
- mcp category
- config/stats category
