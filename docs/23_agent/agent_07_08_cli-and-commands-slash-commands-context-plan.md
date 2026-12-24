---
title: "Agent CLI and Commands - Slash Commands: Context, Plan"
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
  - agent_07_09_cli-and-commands-slash-commands-workflow-debug.md
  - agent_07_10_cli-and-commands-slash-commands-memory-other.md
  - agent_01_system-overview.md
---

# Agent CLI and Commands - Slash Commands: Context, Plan

- System Overview → [agent_01_system-overview.md](agent_01_system-overview.md)

## Purpose

Documents the purpose and side effects of slash commands in the Context and Plan categories.

## Design Intent

### Context Category

A group of commands for managing context information and history.

| Command | Side Effect | Related State |
|---|---|---|
| `/context` | None | Displays history size, budget, system prompt, token count or estimate, Repository Context status, and git state; per-category token usage of Repository Context and Episodic Memory beside the system prompt, conversation, tool schemas, and response reserve (not yet implemented, SHARED-003) |
| `/compact` | LLM call (compression) | Immediately compresses history |

### Context Budget

The final payload is budgeted across the system prompt, Repository Context, Episodic Memory, conversation history, tool schemas, the current input, and the response reserve. The budget evaluation classifies content in this reduction order: low-ranked Episodic Memory, then low-ranked Repository Context sections, then older conversation history, and the diagnostics report that classification. The turn path removes nothing at the send point: a payload that would need a reduction is refused fail-closed and recorded as `REASON_IRREDUCIBLE_OVERFLOW` in `scripts/agent/context_budget.py`. Mandatory canonical Repository Context is never silently removed. The full definition is in [agent_11_01](agent_11_01_memory-overview-and-modes.md).

### Plan Category

| Command | Side Effect | Related State |
|---|---|---|
| `/plan` | None | Toggles `ctx.conv.plan_mode` |

## Responsibility Boundary

- **Context**: Displaying context information and managing history
- **Plan**: Toggling plan mode

## Keywords

- context category
- plan category
