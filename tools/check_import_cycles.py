#!/usr/bin/env python3
"""tools/check_import_cycles.py — Read-only scan: multi-node cycles among agent.* imports.

Extracted from repeated adversarial-verification runs (AGENTS.md policy 7) for the
sessrev batch: parses every Python file under scripts/ with ast, records module-level
imports whose target is an agent.* module, and reports strongly connected components
with more than one node (Tarjan SCC via networkx).

Scan semantics match the sessrev009 verification scan:
- only module-level imports count: nothing inside a function or class body;
- imports under `if TYPE_CHECKING:` blocks are excluded (annotation-only edges);
- relative imports resolve to their referent: `from .b import y` to `<package>.b` and
  `from . import name` to `<package>.<name>` (the first imported name);
- `try:`/non-TYPE_CHECKING `if:` bodies are scanned (they are runtime module level);
- package composition edges (`agent.workflow -> agent.workflow.state_store`, i.e. a
  package `__init__` importing its own submodule) are excluded from the gated scan:
  every package has them, and the Issue's scan reported them as none. They are
  reported as an informational line instead, with any SCC they take part in.

Usage:
  uv run python tools/check_import_cycles.py

Exit codes: 0 no multi-node cycle, 1 cycles found in the gated scan.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import networkx

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def module_name(path: Path) -> str:
    parts = list(path.relative_to(SCRIPTS).parts)
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = parts[-1].removesuffix(".py")
    return ".".join(parts)


def package_name(path: Path) -> str:
    """Return the package a relative import in `path` resolves against.

    These are the directory parts of the path under `SCRIPTS`: for a module file
    `pkg/mod.py` the containing package `pkg`; for a package `__init__.py`
    `pkg/__init__.py` the package `pkg` itself (impcyc001: the referent of
    `from . import name` in a package `__init__.py` is its own submodule).
    """
    return ".".join(path.relative_to(SCRIPTS).parts[:-1])


def is_type_checking(node: ast.If) -> bool:
    test = node.test
    return isinstance(test, ast.Name) and test.id == "TYPE_CHECKING"


def collect_edges(
    module: str, package: str, body: list[ast.stmt]
) -> list[tuple[str, str]]:
    """Return (importer, target) edges for module-level agent.* imports."""
    edges: list[tuple[str, str]] = []
    for node in body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("agent"):
                    edges.append((module, alias.name))
        elif isinstance(node, ast.ImportFrom):
            target = resolve_target(package, node)
            if target and target.startswith("agent"):
                edges.append((module, target))
        elif isinstance(node, ast.If):
            if not is_type_checking(node):
                edges.extend(collect_edges(module, package, node.body))
        elif isinstance(node, ast.Try):
            edges.extend(collect_edges(module, package, node.body))
    return edges


def resolve_target(package: str, node: ast.ImportFrom) -> str | None:
    if node.level == 0:
        return node.module
    parts = package.split(".")
    base = parts[: len(parts) - (node.level - 1)]
    if node.module:
        base = base + [node.module]
    elif node.names:
        base = base + [node.names[0].name]
    return ".".join(base) if base else None


def is_composition_edge(importer: str, target: str) -> bool:
    return target.startswith(importer + ".")


def sccs(edges: list[tuple[str, str]]) -> list[list[str]]:
    graph = networkx.DiGraph()
    for importer, target in edges:
        graph.add_node(importer)
        graph.add_edge(importer, target)
    return [
        sorted(c) for c in networkx.strongly_connected_components(graph) if len(c) > 1
    ]


def main() -> int:
    edges: list[tuple[str, str]] = []
    for path in SCRIPTS.rglob("*.py"):
        module = module_name(path)
        package = package_name(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        edges.extend(collect_edges(module, package, tree.body))
    gated = [(i, t) for i, t in edges if not is_composition_edge(i, t)]
    cycles = sccs(gated)
    info = [c for c in sccs(edges) if c not in cycles]
    for cycle in info:
        print(f"info: pre-existing package-internal cycle (composition edges): {cycle}")
    if not cycles:
        print(
            f"0 multi-node cycles among {len(set(chain_importers(gated)))} agent.* modules"
        )
        return 0
    for cycle in cycles:
        print(f"cycle component: {cycle}")
    return 1


def chain_importers(edges: list[tuple[str, str]]) -> set[str]:
    result: set[str] = set()
    for importer, target in edges:
        result.add(importer)
        result.add(target)
    return result


if __name__ == "__main__":
    sys.exit(main())
