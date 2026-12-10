#!/usr/bin/env python3
"""tools/replace_stub_dns_pins.py - Rewrites test pins at the shared stub_dns fixture.

For each test module given, deletes the module-level `@pytest.fixture def stub_dns(...)`
block and rewrites every remaining `stub_dns[...]` access to `stub_dns.dns[...]`, so the
pins resolve the shared fixture in `tests/conftest.py` through the unchanged parameter
name. Imports that only the deleted fixture used (`asyncio`, `ipaddress`, `socket`) are
removed only when no remaining reference to the name exists. Nothing is written when a
file has no module-level `stub_dns` fixture definition. Pins that request the fixture and
then patch the resolver themselves are not touched: the rewrite is textual, so a pin body
with no map access stays byte-identical.

Usage:
    python tools/convert_stub_dns_pins.py PATH [PATH ...] [--dry-run]

Exit codes: 0 every file applied, 1 a file that failed validation, 2 a usage error or an
unreadable file.
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text, print_dry_run

FIXTURE_NAME = "stub_dns"
CANDIDATE_IMPORTS = ("asyncio", "ipaddress", "socket")


class Finding:
    def __init__(self, path: str, message: str) -> None:
        self.path = path
        self.message = message

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def _fixture_block(tree: ast.Module) -> tuple[int, int] | None:
    """Return the 1-based inclusive line span of the module fixture definition."""

    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name != FIXTURE_NAME:
            continue
        if not node.decorator_list:
            continue
        start = int(
            min(getattr(dec, "lineno", node.lineno) for dec in node.decorator_list)
        )
        end = node.end_lineno
        if end is None:
            continue
        return start, end
    return None


def convert(path: Path) -> tuple[str, list[str], list[Finding]]:
    """Return the new text, the change summary, and the findings for one file."""

    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    span = _fixture_block(tree)
    if span is None:
        return (
            source,
            [],
            [Finding(str(path), f"no module fixture named {FIXTURE_NAME}")],
        )

    start, end = span
    lines = source.splitlines()
    kept = [
        line for index, line in enumerate(lines, start=1) if not start <= index <= end
    ]
    summary = [f"deleted fixture block lines {start}-{end}"]

    rewritten = 0
    for index, line in enumerate(kept):
        if f"{FIXTURE_NAME}[" in line:
            kept[index] = line.replace(f"{FIXTURE_NAME}[", f"{FIXTURE_NAME}.dns[")
            rewritten += 1
    if rewritten:
        summary.append(f"rewrote {rewritten} map-access lines")

    names = {
        node.id
        for node in ast.walk(ast.parse("\n".join(kept)))
        if isinstance(node, ast.Name)
    }
    for name in CANDIDATE_IMPORTS:
        candidate = f"import {name}"
        if candidate not in kept or name in names:
            continue
        kept.remove(candidate)
        summary.append(f"removed unused import {name}")

    new_text = "\n".join(kept).rstrip() + "\n"
    pins = sum(
        1
        for node in ast.walk(ast.parse(new_text))
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef))
        and any(arg.arg == FIXTURE_NAME for arg in node.args.args)
    )
    summary.append(f"{pins} pins request the fixture")
    return new_text, summary, []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="test modules to convert")
    parser.add_argument(
        "--dry-run", action="store_true", help="print the diff, write nothing"
    )
    args = parser.parse_args(argv)

    findings: list[Finding] = []
    staged: dict[Path, str] = {}
    for raw in args.paths:
        path = Path(raw)
        if not path.is_file():
            findings.append(Finding(raw, "file not found"))
            continue
        new_text, summary, file_findings = convert(path)
        findings.extend(file_findings)
        if file_findings:
            continue
        print(f"{path}: {'; '.join(summary)}")
        if args.dry_run:
            print_dry_run(path, path.read_text(encoding="utf-8"), new_text)
        else:
            staged[path] = new_text

    if findings:
        for finding in findings:
            print(f"FINDING: {finding}")
        return 1
    if not args.dry_run:
        for path, text in staged.items():
            atomic_write_text(path, text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
