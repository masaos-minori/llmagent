#!/usr/bin/env python3
"""check_contract_drift.py — Detect contract drift between mapped source pairs.

Three sub-checks (REQ-007):

    tool_registry  - every config/tool_catalog.toml ``[server.<key>]`` owned_tools
                     list versus the live ``TOOL_LIST`` entry names in the mapped
                     registry file.
    config_dto     - documented top-level keys of each mapped config TOML versus
                     the mapped DTO class's dataclass field names.
    artifact_pairs - payload dict keys each mapped artifact writer emits versus
                     the key set its strict reader requires.

Pairing decisions come only from the mapping containers in
tools/_contract_manifests.py; a domain absent from the mapping fails closed via
MappingError instead of being skipped. All extraction is static (tomllib, ast,
regex): no module under scripts/ is imported and parsed source is never executed.
Findings name the mismatched key and both source files, sorted by
(sub_check, key, file) so output is byte-stable across runs.

Usage:
    python tools/check_contract_drift.py
    python tools/check_contract_drift.py --root <dir> [--sub-check NAME]
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT_DIR))

from tools._contract_manifests import (
    ARTIFACT_CONTRACT_PAIRS,
    CONFIG_DTO_CONTRACTS,
    ArtifactContractPair,
    MappingError,
    ToolRegistrySource,
    tool_registry_source,
)

CATALOG_REL = "config/tool_catalog.toml"
# Pattern text copied from tools/check_docs_consistency._TOOL_LIST_NAME_RE so the
# two checkers stay independently runnable as single-command gates.
_TOOL_LIST_NAME_RE = re.compile(r'\{\s*"name":\s*"([a-z][a-z0-9_]*)"')

SUB_CHECKS = ("tool_registry", "config_dto", "artifact_pairs")


class CheckInputError(RuntimeError):
    """A mapped source file is missing, unreadable, or lacks the mapped symbol."""


@dataclass(frozen=True)
class Issue:
    """One mismatched key and the two source files that disagree about it."""

    file: str
    other_file: str
    key: str
    sub_check: str

    @property
    def message(self) -> str:
        return (
            f"{self.sub_check}: '{self.key}' present in {self.file}, "
            f"absent from {self.other_file}"
        )


def _read_text(root: Path, rel: str) -> str:
    path = root / rel
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CheckInputError(f"cannot read mapped source {rel}: {exc}") from exc


def _parse(root: Path, rel: str) -> ast.Module:
    return ast.parse(_read_text(root, rel), filename=rel)


def _find_function(
    tree: ast.Module, name: str, role: str, rel: str
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
            and node.name == name
        ):
            return node
    raise CheckInputError(f"{role} symbol {name!r} not found in {rel}")


def _string_set(value: ast.expr) -> set[str]:
    """Extract the string members of a set literal or frozenset(set literal)."""
    node = value
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "frozenset"
        and node.args
    ):
        node = node.args[0]
    if isinstance(node, ast.Set):
        return {
            elt.value
            for elt in node.elts
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
        }
    return set()


def _typed_dict_fields(tree: ast.Module) -> dict[str, set[str]]:
    """Return {class name: field names} for every TypedDict class in the module."""

    def base_name(base: ast.expr) -> str:
        if isinstance(base, ast.Name):
            return base.id
        if isinstance(base, ast.Attribute):
            return base.attr
        return ""

    result: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        if not any(base_name(base) == "TypedDict" for base in node.bases):
            continue
        result[node.name] = {
            stmt.target.id
            for stmt in node.body
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name)
        }
    return result


def _annotation_name(annotation: ast.expr | None) -> str:
    if isinstance(annotation, ast.Name):
        return annotation.id
    if isinstance(annotation, ast.Subscript) and isinstance(annotation.value, ast.Name):
        return annotation.value.id
    return ""


# ── sub-check 1: tool catalog versus live tool registries ────────────────────


def _registry_names(root: Path, rel: str) -> set[str]:
    """Extract TOOL_LIST entry names from a mapped file or server directory.

    A directory is scanned for its top-level ``*.py`` files, matching the
    per-server scope tools/generate_reference_table.py uses for split-layout
    servers such as github.
    """
    target = root / rel
    names: set[str] = set()
    if target.is_dir():
        for py_file in sorted(target.glob("*.py")):
            names.update(
                _TOOL_LIST_NAME_RE.findall(py_file.read_text(encoding="utf-8"))
            )
        return names
    names.update(_TOOL_LIST_NAME_RE.findall(_read_text(root, rel)))
    return names


def _tool_registry_drift(root: Path) -> list[Issue]:
    catalog_text = _read_text(root, CATALOG_REL)
    catalog = tomllib.loads(catalog_text)
    servers = catalog.get("server", {})
    if not isinstance(servers, dict):
        raise CheckInputError(f"{CATALOG_REL}: [server] table is missing")
    issues: list[Issue] = []
    for server, table in sorted(servers.items()):
        source: ToolRegistrySource = tool_registry_source(server)
        owned_raw = table.get("owned_tools", []) if isinstance(table, dict) else []
        owned = {str(name) for name in owned_raw}
        live = _registry_names(root, source.tool_list_file)
        for name in sorted(owned - live):
            issues.append(
                Issue(CATALOG_REL, source.tool_list_file, name, "tool_registry")
            )
        for name in sorted(live - owned):
            issues.append(
                Issue(source.tool_list_file, CATALOG_REL, name, "tool_registry")
            )
    return issues


# ── sub-check 2: documented config keys versus DTO fields ────────────────────


def _dto_fields(root: Path, dto_file: str, dto_class: str) -> set[str]:
    tree = _parse(root, dto_file)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == dto_class:
            return {
                stmt.target.id
                for stmt in node.body
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name)
            }
    raise CheckInputError(f"DTO class {dto_class!r} not found in {dto_file}")


def _config_dto_drift(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    for contract in CONFIG_DTO_CONTRACTS:
        data = tomllib.loads(_read_text(root, contract.config_file))
        config_keys = {
            key
            for key in data
            if key not in contract.sections and key not in contract.excluded_keys
        }
        fields = _dto_fields(root, contract.dto_file, contract.dto_class)
        fields -= contract.excluded_keys
        for key in sorted(config_keys - fields):
            issues.append(
                Issue(contract.config_file, contract.dto_file, key, "config_dto")
            )
        for key in sorted(fields - config_keys):
            issues.append(
                Issue(contract.dto_file, contract.config_file, key, "config_dto")
            )
    return issues


# ── sub-check 3: artifact writer payload keys versus strict reader key sets ──


def _imported_typed_dicts(
    root: Path, writer_file: str, tree: ast.Module, names: set[str]
) -> dict[str, set[str]]:
    """Return {name: field names} for *names* that name a TypedDict imported from another module.

    A writer that consumes a shared TypedDict imports it instead of defining it, so the
    spread `{**metadata}` still has to resolve. The module path is resolved under the
    package root of *writer_file* (the first path segment, `scripts` in this repository);
    an import whose module cannot be read or parsed, or whose name is not a TypedDict
    there, is skipped rather than reported.
    """

    package_root = Path(writer_file).parts[0]
    result: dict[str, set[str]] = {}
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        for alias in node.names:
            if alias.name not in names or alias.name in result:
                continue
            path = (
                root / package_root / Path(*node.module.split(".")).with_suffix(".py")
            )
            if not path.is_file():
                continue
            try:
                other = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except (OSError, SyntaxError):
                continue
            fields = _typed_dict_fields(other).get(alias.name)
            if fields:
                result[alias.name] = fields
    return result


def _writer_payload_keys(root: Path, pair: ArtifactContractPair) -> set[str]:
    tree = _parse(root, pair.writer_file)
    func = _find_function(tree, pair.writer_symbol, "writer", pair.writer_file)
    typed_dicts = _typed_dict_fields(tree)
    annotations = {
        arg.arg: _annotation_name(arg.annotation)
        for arg in func.args.args + func.args.kwonlyargs
    }
    typed_dicts |= _imported_typed_dicts(
        root, pair.writer_file, tree, set(annotations.values()) - set(typed_dicts)
    )
    keys: set[str] = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Assign | ast.AnnAssign):
            # Only payload-named dict assignments count: a logger extra={...}
            # dict inside the same function is not the written artifact.
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(
                isinstance(t, ast.Name) and t.id.endswith("payload") for t in targets
            ) and isinstance(node.value, ast.Dict):
                _dict_keys(node.value, keys, typed_dicts, annotations)
        elif isinstance(node, ast.Return) and isinstance(node.value, ast.Dict):
            _dict_keys(node.value, keys, typed_dicts, annotations)
    return keys


def _dict_keys(
    literal: ast.Dict,
    keys: set[str],
    typed_dicts: dict[str, set[str]],
    annotations: dict[str, str],
) -> None:
    for key, value in zip(literal.keys, literal.values, strict=True):
        if key is None:
            # {**metadata} expansion: resolve a parameter annotated with a
            # TypedDict, defined in this module or imported from another one.
            if isinstance(value, ast.Name):
                annotated = annotations.get(value.id, "")
                keys.update(typed_dicts.get(annotated, set()))
        elif isinstance(key, ast.Constant) and isinstance(key.value, str):
            keys.add(key.value)


def _reader_required_keys(root: Path, pair: ArtifactContractPair) -> set[str]:
    tree = _parse(root, pair.reader_file)
    envelope: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "ENVELOPE_KEYS"
            for target in stmt.targets
        ):
            envelope = _string_set(stmt.value)
    func = _find_function(tree, pair.reader_symbol, "reader", pair.reader_file)
    required: set[str] = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "required_keys"
            for target in node.targets
        ):
            required |= _string_set(node.value)
    return required | envelope


def _artifact_key_drift(root: Path) -> list[Issue]:
    issues: list[Issue] = []
    for pair in ARTIFACT_CONTRACT_PAIRS:
        written = _writer_payload_keys(root, pair)
        read_keys = _reader_required_keys(root, pair)
        for key in sorted(written - read_keys):
            issues.append(
                Issue(pair.writer_file, pair.reader_file, key, "artifact_pairs")
            )
        for key in sorted(read_keys - written):
            issues.append(
                Issue(pair.reader_file, pair.writer_file, key, "artifact_pairs")
            )
    return issues


# ── entry point ───────────────────────────────────────────────────────────────

_RUNNERS = {
    "tool_registry": _tool_registry_drift,
    "config_dto": _config_dto_drift,
    "artifact_pairs": _artifact_key_drift,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check tool-catalog, config-DTO, and artifact key-set drift."
    )
    parser.add_argument(
        "--root",
        default=str(ROOT_DIR),
        help="Repository root (or fixture tree) to check.",
    )
    parser.add_argument(
        "--sub-check", choices=SUB_CHECKS, help="Run only this sub-check."
    )
    args = parser.parse_args(argv)
    root = Path(args.root)

    selected = [args.sub_check] if args.sub_check else list(SUB_CHECKS)
    issues: list[Issue] = []
    try:
        for name in selected:
            issues.extend(_RUNNERS[name](root))
    except MappingError as exc:
        print(f"mapping error: {exc}", file=sys.stderr)
        return 1
    except (CheckInputError, tomllib.TOMLDecodeError, SyntaxError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 1

    issues.sort(key=lambda issue: (issue.sub_check, issue.key, issue.file))
    for issue in issues:
        print(issue.message)
    if issues:
        print(f"contract drift: {len(issues)} finding(s)")
        return 1
    if args.sub_check:
        print(f"{args.sub_check}: no drift found.")
    else:
        print("No drift found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
