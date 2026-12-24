#!/usr/bin/env python3
"""scripts/mcp_launcher.py

Unified standalone launcher for individual MCP servers. Finds every MCPServer
subclass under mcp_servers.* by static source analysis (no server module is
imported to list or resolve a key) and launches one by key, for local
development/debugging without hand-editing sys.path or memorizing each server's
entry-point module path. The chosen server's own config file is the only one the
process may read: the restriction is applied before its module is imported.

Usage:
    uv run python scripts/mcp_launcher.py --list
    uv run python scripts/mcp_launcher.py <server_key>
    uv run python scripts/mcp_launcher.py <server_key> --force
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import importlib
import sys
from http import HTTPStatus
from pathlib import Path

import httpx
from shared.config_loader import ConfigLoader

_SCRIPTS_DIR = Path(__file__).resolve().parent
_SERVERS_DIR = _SCRIPTS_DIR / "mcp_servers"


@dataclasses.dataclass(frozen=True)
class ServerMeta:
    """Static description of one MCPServer subclass, read without importing it."""

    key: str
    module: str
    class_name: str
    own_config_file: str
    http_port: int


def _literal_class_attrs(node: ast.ClassDef) -> dict[str, object]:
    """Return the class-level `name = <literal>` assignments of a class body."""
    attrs: dict[str, object] = {}
    for stmt in node.body:
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
        ):
            try:
                attrs[stmt.targets[0].id] = ast.literal_eval(stmt.value)
            except ValueError:
                continue
    return attrs


def _module_bindings(
    tree: ast.Module,
) -> tuple[dict[str, ast.expr], dict[str, tuple[str, str]]]:
    """Return a module's module-level constant values and mcp_servers import bindings.

    Constants are `NAME = <Constant or Name>` and `NAME: <type> = <Constant or Name>`
    assignments; bindings map an imported name (or its alias) to the dotted
    mcp_servers.* module it came from. Only _resolve_class_attr_literal reads
    them; nothing here imports anything.
    """
    constants: dict[str, ast.expr] = {}
    imports: dict[str, tuple[str, str]] = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if stmt.value is not None and isinstance(
                stmt.value, (ast.Constant, ast.Name)
            ):
                constants[stmt.target.id] = stmt.value
        elif (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and isinstance(stmt.value, (ast.Constant, ast.Name))
        ):
            constants[stmt.targets[0].id] = stmt.value
        elif (
            isinstance(stmt, ast.ImportFrom)
            and stmt.module
            and stmt.module.startswith("mcp_servers")
        ):
            for alias in stmt.names:
                if alias.name != "*":
                    imports[alias.asname or alias.name] = (stmt.module, alias.name)
    return constants, imports


def _name_assigned_to(node: ast.ClassDef, attr: str) -> ast.Name | None:
    """Return the name a class assigns to `attr`, or None."""
    for stmt in node.body:
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and stmt.targets[0].id == attr
            and isinstance(stmt.value, ast.Name)
        ):
            return stmt.value
    return None


def _cached_bindings(
    module_path: Path,
    cache: dict[Path, tuple[dict[str, ast.expr], dict[str, tuple[str, str]]] | None],
) -> tuple[dict[str, ast.expr], dict[str, tuple[str, str]]] | None:
    """Parse a module's bindings once; None when the file cannot be parsed."""
    if module_path not in cache:
        try:
            parsed = ast.parse(module_path.read_text(encoding="utf-8"))
        except OSError, SyntaxError, UnicodeDecodeError:
            cache[module_path] = None
        else:
            cache[module_path] = _module_bindings(parsed)
    return cache[module_path]


def _resolve_class_attr_literal(
    node: ast.ClassDef,
    attr: str,
    path: Path,
    cache: dict[Path, tuple[dict[str, ast.expr], dict[str, tuple[str, str]]] | None],
) -> object | None:
    """Resolve a `<attr> = <Name>` class attribute to a literal string.

    Follows same-file module constants and mcp_servers import bindings outward
    from the server module, bounded by a seen set so cycles terminate. Pure AST:
    no imports, no side effects. Returns None when no string literal is reachable.
    """
    start = _name_assigned_to(node, attr)
    if start is None:
        return None
    seen: set[tuple[Path, str]] = set()
    stack: list[tuple[Path, str]] = [(path, start.id)]
    while stack:
        module_path, name = stack.pop()
        if (module_path, name) in seen:
            continue
        seen.add((module_path, name))
        bindings = _cached_bindings(module_path, cache)
        if bindings is None:
            continue
        constants, imports = bindings
        if name in constants:
            value = constants[name]
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return value.value
            if isinstance(value, ast.Name):
                stack.append((module_path, value.id))
        elif name in imports:
            module, original = imports[name]
            target = _SCRIPTS_DIR.joinpath(*module.split(".")).with_suffix(".py")
            if target.is_file():
                stack.append((target, original))
    return None


def _is_mcp_server_subclass(node: ast.ClassDef) -> bool:
    """Return True when a class directly derives from MCPServer."""
    return any(
        isinstance(base, ast.Name) and base.id == "MCPServer" for base in node.bases
    )


def discover_server_metadata() -> dict[str, ServerMeta]:
    """Find every MCPServer subclass under mcp_servers.* keyed by server_key.

    Parses source files with `ast`; nothing is imported, so no module-level side
    effect (config loading, log files, database probes) runs. A file that cannot
    be parsed is skipped with a warning. A `server_name` attribute whose value
    names a module-level constant or an `mcp_servers.*` import binding is resolved
    to that literal by _resolve_class_attr_literal, as is `own_config_file`.
    """
    registry: dict[str, ServerMeta] = {}
    cache: dict[
        Path, tuple[dict[str, ast.expr], dict[str, tuple[str, str]]] | None
    ] = {}
    for path in sorted(_SERVERS_DIR.rglob("*_server.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            print(f"warning: could not parse {path}: {exc}", file=sys.stderr)
            continue
        module = ".".join(path.relative_to(_SCRIPTS_DIR).with_suffix("").parts)
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or not _is_mcp_server_subclass(node):
                continue
            attrs = _literal_class_attrs(node)
            name = attrs.get("server_name")
            if not isinstance(name, str):
                name = _resolve_class_attr_literal(node, "server_name", path, cache)
            if not isinstance(name, str):
                continue
            key = attrs.get("server_key") or name.removesuffix("-mcp")
            config_file = attrs.get("own_config_file")
            if not isinstance(config_file, str):
                config_file = _resolve_class_attr_literal(
                    node, "own_config_file", path, cache
                )
            port = attrs.get("http_port")
            if not isinstance(key, str) or not isinstance(config_file, str):
                continue
            if not isinstance(port, int):
                continue
            registry[key] = ServerMeta(key, module, node.name, config_file, port)
    return registry


def port_is_responding(port: int, timeout: float = 0.5) -> bool:
    """Return True if something is already listening on port's /health endpoint."""
    try:
        resp = httpx.get(f"http://127.0.0.1:{port}/health", timeout=timeout)
        is_up: bool = resp.status_code < HTTPStatus.INTERNAL_SERVER_ERROR
        return is_up  # any response at all indicates something is listening
    except httpx.HTTPError:
        return False


def main() -> None:
    """Entry point for launching MCP servers from the CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "server_key", nargs="?", help="Server key to launch (see --list)"
    )
    parser.add_argument(
        "--list", action="store_true", help="List all discovered server keys"
    )
    parser.add_argument(
        "--force", action="store_true", help="Bypass the port-collision guard"
    )
    args = parser.parse_args()

    registry = discover_server_metadata()
    if args.list or not args.server_key:
        for key in sorted(registry):
            print(key)
        return

    meta = registry.get(args.server_key)
    if meta is None:
        print(
            f"unknown server_key: {args.server_key!r}. Use --list to see available keys.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not args.force and port_is_responding(meta.http_port):
        print(
            f"port {meta.http_port} is already responding — {args.server_key} may be running under the agent. "
            "Use --force to start anyway.",
            file=sys.stderr,
        )
        sys.exit(1)
    ConfigLoader.restrict_to(meta.own_config_file)
    module = importlib.import_module(meta.module)
    getattr(module, meta.class_name)().run_http()


if __name__ == "__main__":
    main()
