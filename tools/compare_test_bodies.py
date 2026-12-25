#!/usr/bin/env uv run python
"""tools/compare_test_bodies.py

Compare same-named test function bodies between two test files.

Reports, per shared test name: the line numbers in each file, whether the statement
bodies are AST-identical when docstrings are stripped, and a unified diff of the
decompiled bodies when they are not. Used by testdup001 consolidation cycles to verify
which copies are byte-identical and which need an assertion union.

Usage:
    uv run python tools/compare_test_bodies.py FILE_A FILE_B [--with-docstrings]
"""

from __future__ import annotations

import argparse
import ast
import difflib
import sys
from pathlib import Path


def _test_functions(tree: ast.AST) -> dict[str, ast.FunctionDef]:
    found: dict[str, ast.FunctionDef] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            found.setdefault(node.name, node)
    return found


def _strip_docstring(func: ast.FunctionDef) -> ast.FunctionDef:
    body = list(func.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    func = ast.FunctionDef(  # noqa: FURB117
        name=func.name,
        args=func.args,
        body=body or [ast.Pass()],
        decorator_list=func.decorator_list,
        returns=func.returns,
        type_comment=func.type_comment,
    )
    ast.fix_missing_locations(func)
    return func


def _docstring(func: ast.FunctionDef) -> str | None:
    body = func.body
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        return str(body[0].value.value)
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file_a")
    parser.add_argument("file_b")
    parser.add_argument(
        "--with-docstrings",
        action="store_true",
        help="compare bodies including docstrings (default: stripped)",
    )
    args = parser.parse_args(argv)

    trees = [
        ast.parse(Path(p).read_text(encoding="utf-8"), filename=p)
        for p in (args.file_a, args.file_b)
    ]
    funcs = [_test_functions(t) for t in trees]
    shared = sorted(set(funcs[0]) & set(funcs[1]))

    identical = 0
    for name in shared:
        a, b = funcs[0][name], funcs[1][name]
        if not args.with_docstrings:
            a_cmp, b_cmp = _strip_docstring(a), _strip_docstring(b)
        else:
            a_cmp, b_cmp = a, b
        same = ast.dump(a_cmp) == ast.dump(b_cmp)
        identical += same
        marker = "IDENTICAL" if same else "DIFFERS"
        print(f"{name}: {marker} (a:{a.lineno} b:{b.lineno})")
        if not same:
            diff = difflib.unified_diff(
                ast.unparse(a_cmp).splitlines(),
                ast.unparse(b_cmp).splitlines(),
                fromfile=f"{args.file_a}:{name}",
                tofile=f"{args.file_b}:{name}",
                lineterm="",
            )
            print("\n".join(diff))
        da, db = _docstring(funcs[0][name]), _docstring(funcs[1][name])
        if da != db:
            print(f"  docstring a: {da!r}")
            print(f"  docstring b: {db!r}")

    print(
        f"\nshared={len(shared)} identical={identical} differing={len(shared) - identical}"
    )
    print(f"only-in-a={sorted(set(funcs[0]) - set(funcs[1]))}")
    print(f"only-in-b={sorted(set(funcs[1]) - set(funcs[0]))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
