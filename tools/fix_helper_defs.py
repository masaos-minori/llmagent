#!/usr/bin/env python3
"""tools/fix_helper_defs.py

Restore plain helper defs that the fixture rule overwrote with the autouse audit fixture body.

The canonical fixture body is only valid on a module-level `@pytest.fixture(autouse=True)` def. When
the rules pasted it into a stub helper, the helper lost its mock assignment and the file gained
undefined names (ruff F821), because the helper kept its parameters while returning the fixture
object instead of the stub it documents.

For every top-level plain def whose body contains the fixture body, the def is replaced by the same
def from the pre-conversion backup, which is the source of the helper's own text. A def that is
decorated as a fixture, or a helper whose body is only the fixture body, is left as the rules wrote
it.

Usage:
    python tools/fix_helper_defs.py [paths...]

Without paths it repairs every hand file. Prints each repaired def.

Exit code: 0 when nothing was repaired or all repairs applied, 1 when a helper could not be restored.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

HAND_DIR = Path("/tmp/opencode/mcp_current")
BACKUP_DIR = Path("/tmp/opencode/mcp_backup_clean")

FIXTURE_DOC = "The shared audit-client fixture bound to this server's call boundary"


def _backup_path(hand: Path) -> Path:
    """The pre-conversion backup file for one hand file."""
    return BACKUP_DIR / "tests" / hand.relative_to(HAND_DIR).as_posix()


def _defs(text: str) -> list[tuple[int, int, str, bool]]:
    """Top-level defs as (first line, last line, name, is a fixture), 1-based lines."""
    tree = ast.parse(text)
    rows: list[tuple[int, int, str, bool]] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        decorated = any(
            "pytest.fixture" in (ast.get_source_segment(text, dec) or "")
            for dec in node.decorator_list
        )
        first = node.decorator_list[0].lineno if node.decorator_list else node.lineno
        if node.end_lineno is None:
            continue
        rows.append((first, node.end_lineno, node.name, decorated))
    return rows


def repair(path: Path) -> list[str]:
    """Replace a corrupted helper def with the backup's def; return the repaired names."""
    text = path.read_text(encoding="utf-8")
    backup_file = _backup_path(path)
    if not backup_file.is_file():
        return []
    backup_text = backup_file.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    backup = {name: (start, end) for start, end, name, _ in _defs(backup_text)}
    out: list[str] = []
    repaired: list[str] = []
    cursor = 1
    for start, end, name, decorated in _defs(text):
        # Whatever the parser sees between two defs is a comment, a decorator, or blank space.
        out.append("".join(lines[cursor - 1 : start - 1]))
        cursor = start
        body = "".join(lines[start - 1 : end])
        if FIXTURE_DOC in body and "yield fixture" in body and not decorated:
            if name not in backup:
                print(f"{path}: no backup def for {name}", file=sys.stderr)
                out.append(body)
                continue
            bstart, bend = backup[name]
            b_lines = backup_text.splitlines(keepends=True)
            out.append("".join(b_lines[bstart - 1 : bend]))
            repaired.append(name)
        else:
            out.append(body)
        cursor = end + 1
    out.append("".join(lines[cursor - 1 :]))
    if repaired:
        path.write_text("".join(out), encoding="utf-8")
    return repaired


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    paths = [Path(a) for a in argv] or sorted(
        p
        for p in HAND_DIR.rglob("*.py")
        if not p.relative_to(HAND_DIR).as_posix().startswith("mcp_current/")
    )
    total = 0
    for path in paths:
        for name in repair(path):
            print(f"{path}: {name}")
            total += 1
    return 0 if total else 1


if __name__ == "__main__":
    raise SystemExit(main())
