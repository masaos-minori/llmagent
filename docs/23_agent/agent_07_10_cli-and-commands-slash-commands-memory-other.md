---
title: "Agent CLI and Commands - Slash Commands: Other and Retired Memory Commands"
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
  - agent_07_07_cli-and-commands-slash-commands-session-mcp.md
  - agent_07_08_cli-and-commands-slash-commands-context-plan.md
  - agent_07_09_cli-and-commands-slash-commands-workflow-debug.md
  - agent_01_system-overview.md
---

# Agent CLI and Commands

- System Overview → [agent_01_system-overview.md](agent_01_system-overview.md)

## Purpose

Documents the legacy `/memory` command and the purpose of the slash commands in the Other category.

## Design Intent

### Legacy Memory Commands

The legacy `/memory` command and its subcommands (status, list, delete, pin, unpin, prune, reindex, rebuild) are no
longer defined in `_COMMANDS` in `scripts/agent/commands/command_defs_list.py`, so the command registry does not
dispatch them and `/help` does not list them. No compatibility alias is retained, and the command is not part of the
supported CLI contract. The name stays in this chapter as the historical record (SHARED-003).

Episodic Memory has no user-facing add, list, search, pin, delete, prune, or rebuild operation: it is generated and managed internally. Its diagnostics belong to `/stats`, `/context`, `/debug verbose`, and `/reload`, and Repository Context reload belongs to `/reload` (see [agent_07_06](agent_07_06_cli-and-commands-hot-reload.md)).

The usage forms below are the historical shape only; the command registry does not register them, and they have no
documented effect. They are kept as the legacy record until the code removal lands (SHARED-003).

| Legacy usage form | Status |
|---|---|
| `/memory status` | Legacy |
| `/memory list [n] [--type semantic\|episodic] [--pinned] [--query <text>]` | Legacy (default 20) |
| `/memory delete <memory_id>` | Legacy |
| `/memory pin <memory_id>` | Legacy |
| `/memory unpin <memory_id>` | Legacy |
| `/memory prune [--days <n>]` | Legacy |
| `/memory reindex [--fts\|--vec]` | Legacy |
| `/memory rebuild [--confirm] [--allow-loss]` | Legacy |

### Other Category

`/help` displays this help output.

## Responsibility Boundary

- **Memory**: None; the legacy memory commands are not registered
- **Other**: Help display

## Keywords

- legacy memory commands
