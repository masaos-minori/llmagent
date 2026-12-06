"""scripts/agent/commands/enums.py

Domain enums for built-in slash-command handlers.
"""

from __future__ import annotations

from enum import StrEnum


class CommandKind(StrEnum):
    """Categories of slash commands available in the agent REPL."""

    SESSION = "session"
    CONTEXT = "context"
    DB = "db"
    DEBUG = "debug"
    MCP = "mcp"
    TOOLING = "tooling"
    CONFIG = "config"


class DbAction(StrEnum):
    """Actions available under the legacy /db command group, absent from _COMMANDS."""

    STATS = "stats"
    HEALTH = "health"
    CHECKPOINT = "checkpoint"
    VACUUM = "vacuum"
    PURGE = "purge"
    RECOVER = "recover"
    RETENTION = "retention"
    LIST = "list"


class McpAction(StrEnum):
    """Actions available under the /mcp command group."""

    STATUS = "status"
    PROBE = "probe"


class SessionAction(StrEnum):
    """Actions available under the /session command group."""

    LIST = "list"
    LOAD = "load"
    RENAME = "rename"
    DELETE = "delete"
