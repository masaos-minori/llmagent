"""scripts/mcp_servers/github/__init__.py — GitHub MCP server package; the `server` alias loads the server module lazily."""

from __future__ import annotations

import importlib
from types import ModuleType

__all__ = ["server"]

_ALIASES = {"server": "github_server"}


def __getattr__(name: str) -> ModuleType:
    """Import a submodule alias on first access so importing the package runs no server code."""
    target = _ALIASES.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(f"{__name__}.{target}")
    globals()[name] = module
    return module
