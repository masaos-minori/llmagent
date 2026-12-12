#!/usr/bin/env python3
"""tools/scan_test_assert_shapes.py

Read-only AST scan of test modules for the assertion shapes the test-quality pass replaces:
a test whose body has no assertion, an assertion inside a conditional branch, and a disjunctive
(`or`) assertion (`python-test-and-fix` AC-2). A test that only expects an exception
(`pytest.raises`) counts as an assertion, so it is not reported.

A helper name that performs the assertion is not visible from the AST alone, so the helper names
are arguments (`--helper`, repeatable) and the tool owns no helper name. A test that calls one of
them is treated as asserting.

Read-only: prints one line per reported test, never modifies anything.

Usage:
    uv run python tools/scan_test_assert_shapes.py [test_file ...]
    uv run python tools/scan_test_assert_shapes.py tests/ --helper rejection_code --helper reported_codes

Exit codes:
    0  no reported shape
    1  at least one test was reported
    2  usage or read/parse error
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

DEFAULT_HELPERS = {
    "rejection_code",
    "reported_codes",
    "record_strings",
    "pipeline_message",
}


def _call_name(func: ast.expr) -> str:
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def _has_assert(node: ast.AST, helpers: set[str]) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Assert):
            return True
        if isinstance(child, ast.Call):
            name = _call_name(child.func)
            # `raises` is the pytest.raises context manager, which is an assertion.
            if name.startswith("assert") or name == "raises" or name in helpers:
                return True
    return False


def scan_file(path: Path, helpers: set[str]) -> list[str]:
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    findings: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not node.name.startswith("test_"):
            continue
        conditional = sorted(
            {
                branch.lineno
                for branch in ast.walk(node)
                if isinstance(branch, ast.If)
                and any(isinstance(x, ast.Assert) for x in ast.walk(branch))
            }
        )
        disjunctive = sorted(
            {
                stmt.lineno
                for stmt in ast.walk(node)
                if isinstance(stmt, ast.Assert)
                and isinstance(stmt.test, ast.BoolOp)
                and isinstance(stmt.test.op, ast.Or)
            }
        )
        if not _has_assert(node, helpers) or conditional or disjunctive:
            findings.append(
                f"{path}:{node.lineno}: {node.name} "
                f"no_assert={not _has_assert(node, helpers)} cond_if={conditional} disj={disjunctive}"
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report test bodies with no, conditional, or disjunctive assertions."
    )
    parser.add_argument(
        "paths", nargs="+", help="test files, or directories to walk for test_*.py"
    )
    parser.add_argument(
        "--helper",
        action="append",
        default=[],
        help="a helper name that performs the assertion (repeatable); defaults to the recorded helper set",
    )
    args = parser.parse_args(argv)

    helpers = set(DEFAULT_HELPERS)
    helpers.update(args.helper)

    files: list[Path] = []
    for raw in args.paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("test_*.py") if p.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            print(f"not readable: {raw}")
            return 2

    findings: list[str] = []
    for path in files:
        try:
            findings.extend(scan_file(path, helpers))
        except (OSError, SyntaxError) as exc:
            print(f"cannot parse {path}: {exc}")
            return 2

    for finding in findings:
        print(finding)
    print(f"scanned {len(files)} file(s), reported {len(findings)} test(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
