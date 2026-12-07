"""tests/mcp_servers/mdq/_boundary_ast.py
AST decisions for the MDQ/RAG boundary test: alias-aware import resolution, call sites
that create a SQLite connection, and the exception record shape.

The helper returns decisions, not verdicts. The rule sets — which package pairs are
forbidden, which modules own a database, which call names count — live in
`test_mdq_rag_boundary.py`, so policy and parsing stay in separate modules. Dynamic
access through `importlib` or `getattr` is not resolved: the decisions are static only.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class ExceptionRecord:
    """One interface-level exception in the Exception Record Fields shape
    (section `Exception Record Fields` of
    `docs/00_governance/governance_03_issue-and-uncertainty-management.md`): the rule
    it covers, the scanned module it names, the reason the finding is not fixed now, who
    accepted it, and when it must be re-reviewed. An exception without an expiration date
    is not valid."""

    rule: str
    module: str
    reason: str
    owner: str
    expiry: date


@dataclass(frozen=True)
class CallSite:
    """A call whose function resolves to the named target, with the string argument when
    the argument is statically resolvable."""

    callee: str
    line: int
    argument: str | None


@dataclass(frozen=True)
class ModuleDecision:
    """The parsed decisions for one file: resolved import names and resolved call sites."""

    path: Path
    imports: tuple[str, ...]
    calls: tuple[CallSite, ...]


def analyze(path: Path) -> ModuleDecision:
    """Parse one file once and return the decisions the boundary test needs."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return ModuleDecision(
        path=path, imports=resolve_imports(tree), calls=call_sites(tree)
    )


def resolve_imports(tree: ast.Module) -> tuple[str, ...]:
    """Resolved dotted names for `import x`, `import x as y`, and `from x import y`.

    `from mcp_servers import mdq` resolves to `mcp_servers.mdq` as well as `mcp_servers`,
    which is what an alias-aware check needs and a substring scan cannot see.
    """
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(_import_names(node))
        elif isinstance(node, ast.ImportFrom):
            names.extend(_import_from_names(node))
    return tuple(names)


def call_sites(tree: ast.Module) -> tuple[CallSite, ...]:
    """Call sites whose function resolves through a module name or a binding, including a
    call inside a function body. Text in a comment or docstring is not a call site."""
    bindings = _bindings(tree)
    sites: list[CallSite] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            callee = _resolve(node.func, bindings)
            if callee:
                sites.append(CallSite(callee, node.lineno, _static_argument(node)))
    return tuple(sites)


def connection_call_sites(
    tree: ast.Module, targets: frozenset[str]
) -> tuple[CallSite, ...]:
    """Call sites whose resolved function is one of `targets`.

    Which names count as connection creation is the caller's policy; this module only
    resolves what a call actually refers to, so it cannot grant or deny a call.
    """
    return tuple(site for site in call_sites(tree) if site.callee in targets)


def _bindings(tree: ast.Module) -> dict[str, str]:
    """Name bound to what: the dotted name each import binds a local name to."""
    bindings: dict[str, str] = {}
    for node in ast.walk(tree):
        bindings.update(_node_bindings(node))
    return bindings


def _node_bindings(node: ast.AST) -> dict[str, str]:
    if isinstance(node, ast.Import):
        return _import_bindings(node)
    if isinstance(node, ast.ImportFrom):
        return _import_from_bindings(node)
    return {}


def _import_bindings(node: ast.Import) -> dict[str, str]:
    return {(alias.asname or alias.name): alias.name for alias in node.names}


def _import_from_bindings(node: ast.ImportFrom) -> dict[str, str]:
    if not node.module:
        return {}
    prefix = f"{node.module}."
    return {(alias.asname or alias.name): prefix + alias.name for alias in node.names}


def _resolve(func: ast.expr, bindings: dict[str, str]) -> str:
    """The dotted name a call's function resolves to, through the module name or a binding."""
    if isinstance(func, ast.Attribute):
        base = bindings.get(_root_name(func.value), "")
        return f"{base}.{func.attr}" if base else ""
    if isinstance(func, ast.Name):
        return bindings.get(func.id, "")
    return ""


def _root_name(node: ast.expr) -> str:
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else ""


def _import_names(node: ast.Import) -> list[str]:
    return [alias.name for alias in node.names]


def _import_from_names(node: ast.ImportFrom) -> list[str]:
    if not node.module:
        return []
    return [node.module, *[f"{node.module}.{alias.name}" for alias in node.names]]


def _static_argument(node: ast.Call) -> str | None:
    """The first string argument, when it is a plain string constant."""
    for arg in node.args:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    return None
