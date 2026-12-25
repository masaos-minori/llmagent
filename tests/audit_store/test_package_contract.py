"""
tests/audit_store/test_package_contract.py
Contract test for the audit_store import-layer contract (implementation procedure 11).

REQ-010 layer contract for `scripts/audit_store/`: the package is importable by
`agent` and `mcp_servers` and imports nothing from them, from `rag`, or from `db`.

The declared contract is read from `.importlinter` at test time, so the test fails
when the contract is removed or narrowed; the forbidden package list is not restated
in the test. The import scan is AST-based, following
`tests/mcp_servers/mdq/test_mdq_rag_boundary.py`, so comment and docstring text
cannot produce a violation.

Source: plans/done/20261203-072812_auditsql002_audit-event-store-contract.md.
"""

from __future__ import annotations

import ast
import configparser
from pathlib import Path

import pytest

pytestmark = [pytest.mark.contract]

ROOT = Path(__file__).resolve().parents[2]
IMPORTLINTER = ROOT / ".importlinter"
PACKAGE_DIR = ROOT / "scripts" / "audit_store"
CONTRACT_ID = "importlinter:contract:audit-store-is-leaf"


def _parse(text: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser()
    parser.read_string(text)
    return parser


def _value(parser: configparser.ConfigParser, section: str, option: str) -> str:
    """Read one contract option value; an absent option is an empty value."""
    return parser.get(section, option, fallback="")


def _names(value: str) -> set[str]:
    """Split a contract list value into module names."""
    return {line.strip() for line in value.splitlines() if line.strip()}


def _audit_contract(parser: configparser.ConfigParser) -> str | None:
    """Return the contract section whose source_modules is audit_store, or None."""
    sections: list[str] = parser.sections()
    for section in sections:
        if not section.startswith("importlinter:contract:"):
            continue
        if _names(_value(parser, section, "source_modules")) == {"audit_store"}:
            return section
    return None


def _imported_roots(path: Path) -> set[str]:
    """Top-level package names the module imports from (AST only)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            # level > 0 is a relative import inside the package.
            if node.level == 0 and node.module:
                roots.add(node.module.split(".")[0])
    return roots


class TestDeclaredContract:
    def test_audit_store_is_a_root_package(self) -> None:
        parser = _parse(IMPORTLINTER.read_text(encoding="utf-8"))
        assert "audit_store" in _names(_value(parser, "importlinter", "root_packages"))

    def test_declared_contract_names_the_forbidden_packages(self) -> None:
        parser = _parse(IMPORTLINTER.read_text(encoding="utf-8"))
        section = _audit_contract(parser)
        assert section == CONTRACT_ID
        assert _names(_value(parser, section, "forbidden_modules")) == {
            "agent",
            "mcp_servers",
            "rag",
            "db",
        }

    def test_removed_contract_is_detected(self) -> None:
        """The test reads the file rather than restating it, so a narrowed or
        removed contract fails instead of passing silently."""
        parser = _parse(
            "[importlinter]\nroot_packages =\n    audit_store\n\n"
            "[importlinter:contract:shared-is-leaf]\n"
            "source_modules =\n    shared\n"
            "forbidden_modules =\n    agent\n"
        )
        assert _audit_contract(parser) is None


class TestPackageImports:
    @pytest.mark.repo_scan
    def test_no_module_imports_a_forbidden_package(self) -> None:
        parser = _parse(IMPORTLINTER.read_text(encoding="utf-8"))
        section = _audit_contract(parser)
        assert section is not None
        forbidden = _names(_value(parser, section, "forbidden_modules"))
        modules = sorted(PACKAGE_DIR.glob("*.py"))
        assert modules
        for path in modules:
            roots = _imported_roots(path)
            assert not (roots & forbidden), (
                f"{path.relative_to(ROOT)} imports {roots & forbidden}"
            )

    def test_comment_text_cannot_produce_a_violation(self, tmp_path: Path) -> None:
        module = tmp_path / "m.py"
        module.write_text(
            '"""Docstring that mentions agent and db."""\n'
            "# a comment that mentions agent\n"
            "from shared.write_outcome import WriteOutcome\n",
            encoding="utf-8",
        )
        assert _imported_roots(module) == {"shared"}
