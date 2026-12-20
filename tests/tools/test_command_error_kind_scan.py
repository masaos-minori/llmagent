"""tests/tools/test_command_error_kind_scan.py

Retired-name scan for command-layer error kinds (REQ-005, plan
plans/20261220-133103_cmdrev006_command-parse-error-unused.md). `CommandParseError` is removed
because no raise site produces it, so this module is the absence pin for the removal. The second
test keeps the documentation honest: every error kind the `[usage]` row names must have a raise
site in the command layer, so a future error kind without a producer fails here deliberately.

`docs/` is kept out of `SCAN_ROOTS` because documentation legitimately names retired identifiers
as historical record, so a bare scan would fail; it is scanned separately by
`find_retired_name_hits_in_docs`, which skips every line accepted by
`tools/_docs_consistency_lib.py` `is_historical_line`. Plans, issues and implementations are
outside the scan roots, so the records of this decision are allowed.

The test reads repository text only and imports nothing from `scripts/`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tools._docs_consistency_lib import is_historical_line

REPO_ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = ("scripts", "config", "deploy", "tools")
TEXT_SUFFIXES = {".py", ".toml", ".yaml", ".yml", ".sh", ".sql", ".json", ".txt"}
CACHE_DIRS = {"__pycache__", ".mypy_cache", ".grimp_cache"}

RETIRED_NAMES: tuple[str, ...] = ("CommandParseError",)

COMMANDS_DIR = "scripts/agent/commands"
EXCEPTIONS_FILE = "scripts/agent/commands/exceptions.py"
USAGE_ROW_FILE = "docs/23_agent/agent_07_03_cli-and-commands-command-registry.md"
USAGE_ROW_PREFIX = "- `[usage]`"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _text_files(root: Path) -> list[Path]:
    """Return every scanned text file under the scan roots of `root`."""

    files: list[Path] = []
    for root_name in SCAN_ROOTS:
        for path in sorted((root / root_name).rglob("*")):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if any(cache in path.parts for cache in CACHE_DIRS):
                continue
            files.append(path)
    return files


def find_retired_name_hits(repo_root: Path) -> list[str]:
    """Return every `rel:line` under the scan roots carrying a retired error kind."""

    hits: list[str] = []
    for path in _text_files(repo_root):
        rel = path.relative_to(repo_root)
        for line_no, line in enumerate(_read(path).splitlines(), start=1):
            if any(name in line for name in RETIRED_NAMES):
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    return sorted(hits)


def find_retired_name_hits_in_docs(repo_root: Path) -> list[str]:
    """Return every live `rel:line` under `docs/` carrying a retired error kind.

    A line that `is_historical_line` accepts names a retired identifier as historical
    record and is not a reintroduced reference.
    """

    hits: list[str] = []
    for path in sorted((repo_root / "docs").rglob("*.md")):
        rel = path.relative_to(repo_root)
        for line_no, line in enumerate(_read(path).splitlines(), start=1):
            if any(name in line for name in RETIRED_NAMES) and not is_historical_line(
                line
            ):
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    return sorted(hits)


def usage_row_error_kinds(repo_root: Path) -> list[str]:
    """Return the error-kind names the `[usage]` documentation row lists."""

    row = next(
        line
        for line in _read(repo_root / USAGE_ROW_FILE).splitlines()
        if line.startswith(USAGE_ROW_PREFIX)
    )
    return re.findall(r"`([A-Za-z_][A-Za-z0-9_]*Error)`", row)


def raised_error_names(repo_root: Path) -> set[str]:
    """Return the error-kind names the command layer raises."""

    names: set[str] = set()
    for path in sorted((repo_root / COMMANDS_DIR).rglob("*.py")):
        for node in ast.walk(ast.parse(_read(path))):
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            exc = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
            if isinstance(exc, ast.Name):
                names.add(exc.id)
    return names


def subclass_names(repo_root: Path, base: str) -> set[str]:
    """Return the command-layer exception classes that inherit from `base`."""

    tree = ast.parse(_read(repo_root / EXCEPTIONS_FILE))
    return {
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef)
        and any(isinstance(b, ast.Name) and b.id == base for b in node.bases)
    }


@pytest.mark.repo_scan
def test_retired_error_kind_is_absent_from_the_scan_roots() -> None:
    """No scanned file may carry `CommandParseError` after the removal (REQ-005)."""

    hits = find_retired_name_hits(REPO_ROOT)
    assert not hits, "retired error kinds found in the scan roots:\n" + "\n".join(hits)


@pytest.mark.repo_scan
def test_retired_error_kind_is_absent_from_live_docs_lines() -> None:
    """No live documentation line may name an error kind the command layer does not produce."""

    hits = find_retired_name_hits_in_docs(REPO_ROOT)
    assert not hits, "retired error kinds in live docs lines:\n" + "\n".join(hits)


@pytest.mark.repo_scan
def test_every_docs_error_kind_has_a_raise_site() -> None:
    """The `[usage]` row names only error kinds with a raise site or a produced subclass."""

    kinds = usage_row_error_kinds(REPO_ROOT)
    assert kinds, "the [usage] row names no error kind"
    produced = raised_error_names(REPO_ROOT)
    for name in kinds:
        producers = {name} | subclass_names(REPO_ROOT, name)
        assert producers & produced, f"{name} has no raise site in the command layer"
    for retired in RETIRED_NAMES:
        assert retired not in kinds, f"{retired} is named by the [usage] row"
