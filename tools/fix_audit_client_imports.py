#!/usr/bin/env python3
"""tools/fix_audit_client_imports.py

Move `audit_client` out of the `mcp_servers.audit` import and into the `mcp_servers.dispatch` import.

The process-bound client accessor is the call boundary's, so it is owned by
`scripts/mcp_servers/dispatch.py`; `scripts/mcp_servers/audit.py` builds and appends events but does
not hold the binding (Plan rows 22, 23). A consumer that names `audit_client` in the audit import
fails at runtime, because that module never exports the accessor. This tool rewrites the import block
in place: the name is removed from the audit block and added to the dispatch block, creating the
dispatch block after the audit block when the file has none. Import order inside each block and the
block order are left as they are, so the rewrite stays inside the file's existing style.

Files are reported, not written, unless `--apply` is given.

Usage:
    python tools/fix_audit_client_imports.py [--apply] [paths...]

Without paths the tool scans `scripts/`. A path may be a file or a directory.

Exit codes: 0 when nothing to change, 1 when a change was found or applied.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_MODULE = "mcp_servers.audit"
DISPATCH_MODULE = "mcp_servers.dispatch"
NAME = "audit_client"

_BLOCK = re.compile(
    r"^from (?P<module>[\w.]+) import \((?P<names>[^)]*)\)",
    re.MULTILINE,
)
_SINGLE = re.compile(
    r"^from (?P<module>[\w.]+) import (?P<names>[^\n(]+)$", re.MULTILINE
)


def _sorted_names(names: list[str]) -> list[str]:
    """Names in the order ruff's isort puts them in: case-insensitive alphabetical."""
    return sorted(names, key=str.lower)


def _rewrite_block(match: re.Match[str]) -> str:
    """Rewrite one audit import block that carries `audit_client`."""
    if match.group("module") != AUDIT_MODULE:
        return match.group(0)
    names = [n.strip() for n in match.group("names").split(",") if n.strip()]
    if NAME not in names:
        return match.group(0)
    names.remove(NAME)
    if not names:
        return ""
    lines = [f"from {AUDIT_MODULE} import ("]
    lines.extend(f"    {name}," for name in _sorted_names(names))
    lines.append(")")
    return "\n".join(lines)


def _rewrite_single(match: re.Match[str]) -> str:
    """Rewrite one single-line audit import that carries `audit_client`."""
    if match.group("module") != AUDIT_MODULE:
        return match.group(0)
    names = [n.strip() for n in match.group("names").split(",") if n.strip()]
    if NAME not in names:
        return match.group(0)
    names.remove(NAME)
    if not names:
        return ""
    return f"from {AUDIT_MODULE} import " + ", ".join(_sorted_names(names))


def _find_dispatch_block(text: str) -> re.Match[str] | None:
    """The file's existing dispatch import, block or single-line form."""
    for match in _BLOCK.finditer(text):
        if match.group("module") == DISPATCH_MODULE:
            return match
    for match in _SINGLE.finditer(text):
        if match.group("module") == DISPATCH_MODULE:
            return match
    return None


def fix_text(text: str) -> str:
    """Return the text with `audit_client` moved to the dispatch import."""
    moved: list[re.Match[str]] = []
    for match in list(_BLOCK.finditer(text)) + list(_SINGLE.finditer(text)):
        names = [n.strip() for n in match.group("names").split(",") if n.strip()]
        if match.group("module") == AUDIT_MODULE and NAME in names:
            moved.append(match)
    if not moved:
        return text
    for match in moved:
        rewrite = (
            _rewrite_block(match)
            if "(" in match.group("names")
            else _rewrite_single(match)
        )
        text = text.replace(match.group(0) + "\n", rewrite + "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    dispatch = _find_dispatch_block(text)
    if dispatch is None:
        # No dispatch import to join: create one after the audit import.
        anchors = [
            m
            for m in list(_BLOCK.finditer(text)) + list(_SINGLE.finditer(text))
            if m.group("module") == AUDIT_MODULE
        ]
        if not anchors:
            return text
        anchor = anchors[0]
        insertion = f"from {DISPATCH_MODULE} import {NAME}"
        end = text.find("\n", anchor.start())
        end = len(text) if end == -1 else end
        return text[:end] + "\n" + insertion + text[end:]
    names = [n.strip() for n in dispatch.group("names").split(",") if n.strip()]
    if NAME in names:
        return text
    names.append(NAME)
    ordered = _sorted_names(names)
    if len(ordered) == 1:
        replacement = f"from {DISPATCH_MODULE} import {ordered[0]}"
    else:
        replacement = f"from {DISPATCH_MODULE} import ("
        replacement += "".join(f"\n    {name}," for name in ordered)
        replacement += "\n)"
    return text.replace(dispatch.group(0), replacement)


def _targets(paths: list[str]) -> list[Path]:
    roots = [Path(p) if Path(p).is_absolute() else REPO_ROOT / p for p in paths]
    files: list[Path] = []
    for root in roots:
        if root.is_dir():
            files.extend(sorted(root.rglob("*.py")))
        elif root.is_file():
            files.append(root)
    return files


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Move audit_client to the dispatch import."
    )
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)

    changed = 0
    for path in _targets(args.paths or [str(REPO_ROOT / "scripts")]):
        text = path.read_text(encoding="utf-8")
        fixed = fix_text(text)
        if fixed == text:
            continue
        changed += 1
        print(
            f"{path.relative_to(REPO_ROOT)}: audit_client moved to the dispatch import"
        )
        if args.apply:
            path.write_text(fixed, encoding="utf-8")
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
