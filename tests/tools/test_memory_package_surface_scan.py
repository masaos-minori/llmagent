"""tests/tools/test_memory_package_surface_scan.py

Surface scan for `scripts/agent/memory/__init__.py` (plan
20261220-123259_memrev013_memory-package-all-surface.md, REQ-006). The package file is a
docstring-only file: the declared surface and the package-level import block were removed, so
this scan locks the three facts the removal produced - no surface block, no package-level
import of a leading-underscore name, and a docstring sub-module list equal to the `.py`
sub-modules the directory holds.

The test reads repository text only and imports nothing from `scripts/`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_DIR = REPO_ROOT / "scripts" / "agent" / "memory"
PACKAGE_FILE = PACKAGE_DIR / "__init__.py"

_SUB_MODULE_LINE = re.compile(r"^  (?P<name>[a-z_]+) +: ", re.MULTILINE)


def _package_tree() -> ast.Module:
    return ast.parse(PACKAGE_FILE.read_text(encoding="utf-8"))


def test_package_declares_no_surface_block() -> None:
    """No `__all__` may appear in the package file (REQ-002)."""
    source = PACKAGE_FILE.read_text(encoding="utf-8")
    assert "__all__" not in source


def test_package_imports_no_private_name_at_package_level() -> None:
    """The file has no package-level import at all, so no private name is exported (REQ-003)."""
    imports = [
        node
        for node in _package_tree().body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    assert imports == []


@pytest.mark.repo_scan
def test_docstring_sub_module_list_matches_the_directory() -> None:
    """Every `.py` sub-module is listed once and nothing else is listed (REQ-004)."""
    docstring = ast.get_docstring(_package_tree())
    assert docstring is not None
    listed = {match.group("name") for match in _SUB_MODULE_LINE.finditer(docstring)}
    on_disk = {
        path.stem for path in PACKAGE_DIR.glob("*.py") if path.stem != "__init__"
    }
    assert listed == on_disk
