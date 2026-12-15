"""scripts/shared/tool_catalog.py — Shared `config/tool_catalog.toml` reader.

The catalog is DATA: it crosses no import boundary, so it is read at runtime rather
than imported as a module. Both the Agent lifecycle (which needs the server's
`required_capability` for report-based readiness) and MCP tool discovery read it
through this one reader, so the file path and the shape of the `[server.<key>]`
entry are defined once.

File-authorization boundary: the tool catalog is the approved exception to
`ConfigLoader` file-authorization; it is data read outside `ConfigLoader`, so
no `ConfigPermissionError` check applies to that read.

`shared` is a leaf layer, so this module performs no logging itself (the resolver
below only calls the `warn` callable its caller supplies) and imports nothing from
`agent`, `mcp_servers`, `rag`, or `db`.
"""

from __future__ import annotations

import tomllib
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from shared.runtime_paths import resolve_config_dir

TOOL_CATALOG_FILENAME = "tool_catalog.toml"


def load_tool_catalog(config_dir: str | Path | None = None) -> dict[str, Any]:
    """Load `config/tool_catalog.toml`.

    Args:
        config_dir: Optional config directory; resolved the same way every other
            config-directory reader does when omitted.

    Returns:
        The parsed catalog.

    Raises:
        OSError: The file is missing or unreadable.
        tomllib.TOMLDecodeError: The file is not valid TOML.
    """
    path = resolve_config_dir(config_dir) / TOOL_CATALOG_FILENAME
    return tomllib.loads(path.read_text(encoding="utf-8"))


def required_capability_for(catalog: Mapping[str, Any], server_key: str) -> str | None:
    """Return the catalog `required_capability` declared for *server_key*.

    Returns None when the server has no `[server.<key>]` entry or declares no
    `required_capability`, which is the shape the readiness helpers read as the
    legacy `ready` fallback (D-6).
    """
    entry = catalog.get("server", {}).get(server_key)
    if not isinstance(entry, Mapping):
        return None
    value = entry.get("required_capability")
    return value if isinstance(value, str) else None


def required_capability_or_none(
    server_key: str,
    *,
    warn: Callable[..., None],
    context: str,
    config_dir: str | Path | None = None,
) -> str | None:
    """Resolve the catalog `required_capability` for *server_key*, failing open.

    This is the single handler of the catalog read for the readiness path: a missing
    or unreadable catalog warns through *warn* and resolves to None, so the caller
    reads the health body through the legacy `ready` fallback (D-6). The fail-closed
    FATAL for a missing catalog stays at tool discovery, which is the enforcement
    point for REQ-005. The catalog is read once per call; nothing is cached.

    Args:
        server_key: Server identifier key.
        warn: Caller-supplied warning callable, called as
            `warn(format, context, server_key, exc)`. The module does not log by
            itself, so the caller owns the record.
        context: The caller's warning prefix, e.g. `Lifecycle`.
        config_dir: Optional config directory passed to `load_tool_catalog`.

    Returns:
        The declared capability, or None when the catalog is unreadable or *server_key*
        declares no `required_capability`.

    Raises:
        No exception escapes: `OSError` and `tomllib.TOMLDecodeError` from
        `load_tool_catalog` are handled here.
    """
    try:
        catalog = load_tool_catalog(config_dir)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        warn("%s: tool catalog unavailable for %r: %s", context, server_key, exc)
        return None
    return required_capability_for(catalog, server_key)
