#!/usr/bin/env python3
"""tools/scan_import_graph.py — Read-only planning aid: grimp fan-in/fan-out and cycle check.

Builds the `scripts/` import graph with grimp over the import-linter root packages, prints
the direct fan-in and fan-out of each named module, and reports every import cycle that
touches one of them. A Plan's `Design` section uses the numbers for the architecture
analysis and the cycle list for the "a new import edge adds no cycle" decision. Read-only:
no network, writes nothing.

Names are grimp's form: the import-linter root package plus the module path
(`mcp_servers.models`); a repository path resolves to it (`scripts/mcp_servers/models.py`
-> `mcp_servers.models`, a package `__init__.py` -> its package).

Usage:
  uv run python tools/scan_import_graph.py MODULE_OR_PATH [MODULE_OR_PATH ...]

Exit codes: 0 completed, 2 usage (no module given).
"""

from __future__ import annotations

import sys
from pathlib import Path

import grimp
import networkx

ROOT_PACKAGES = (
    "agent",
    "db",
    "mcp_servers",
    "rag",
    "shared",
    "eventbus",
    "audit_store",
)


def dotted(path: str) -> str:
    """Resolve a repository path or an already-dotted module name to grimp's form."""
    if "." in path and "/" not in path:
        return path
    parts = [p for p in Path(path).parts if p != "scripts"]
    if not parts:
        return path
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = parts[-1].removesuffix(".py")
    return ".".join(parts)


def main(argv: list[str]) -> int:
    modules = [dotted(a) for a in argv]
    if not modules:
        print(
            "usage: scan_import_graph.py MODULE_OR_PATH [MODULE_OR_PATH ...]",
            file=sys.stderr,
        )
        return 2
    graph = grimp.build_graph(
        ROOT_PACKAGES[0], *ROOT_PACKAGES[1:], include_external_packages=False
    )
    adjacency: dict[str, set[str]] = {
        module: set(graph.find_modules_directly_imported_by(module))
        for module in graph.modules
    }
    for module in modules:
        if module not in adjacency:
            print(f"{module}: not in graph")
            continue
        importers = sorted(m for m, edges in adjacency.items() if module in edges)
        print(
            f"{module}: fan-in {len(importers)} fan-out {len(adjacency[module])} -> {sorted(adjacency[module])}"
        )
    cycles = [
        c
        for c in networkx.simple_cycles(networkx.DiGraph(adjacency))
        if any(m in modules for m in c)
    ]
    if cycles:
        for cycle in cycles:
            print("cycle: " + " -> ".join(cycle))
    else:
        print("cycles touching the named modules: none")
    print("candidates only; a missing consumer or edge is not evidence of absence")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
