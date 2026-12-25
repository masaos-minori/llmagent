#!/usr/bin/env uv run python
"""tools/compare_assertion_subsumption.py

Per-pair assertion-subsumption report for two test files sharing test names.

For every test name defined in both files, extracts the assertion expressions
(AST-normalized via ast.unparse, assertion messages excluded) from the COPY
file and checks whether each appears:
  - in the same-named HOME counterpart, and
  - anywhere in the HOME file (union of all home-test assertions).

A copy whose assertions are all present in its counterpart is a removal
candidate under testdup001 REQ-005 ("remove only fully subsumed copies").
Pairs with copy-only assertions are keeps needing a keep-reason comment; their
non-AST-identical literals (different fixture setups) require manual review.

Usage:
    uv run python tools/compare_assertion_subsumption.py COPY_FILE HOME_FILE
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path


def _test_functions(path: str) -> dict[str, ast.FunctionDef]:
    tree = ast.parse(Path(path).read_text(encoding="utf-8"), filename=path)
    found: dict[str, ast.FunctionDef] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            found.setdefault(node.name, node)
    return found


def _assertions(func: ast.FunctionDef) -> list[str]:
    out: list[str] = []
    for node in ast.walk(func):
        if isinstance(node, ast.Assert):
            out.append(ast.unparse(node.test))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("copy_file")
    parser.add_argument("home_file")
    args = parser.parse_args(argv)

    copy = _test_functions(args.copy_file)
    home = _test_functions(args.home_file)
    home_all: set[str] = set()
    for func in home.values():
        home_all.update(_assertions(func))

    shared = sorted(set(copy) & set(home))
    for name in shared:
        copy_asserts = _assertions(copy[name])
        home_asserts = _assertions(home[name])
        missing_any = [a for a in copy_asserts if a not in home_all]
        extra_home = [a for a in home_asserts if a not in set(copy_asserts)]
        verdict = "SUBSUMED" if not missing_any else "KEEP"
        print(f"{name}: {verdict} copy={len(copy_asserts)} home={len(home_asserts)}")
        for a in missing_any:
            print(f"  copy-only assert: {a}")
        for a in extra_home:
            print(f"  home-extra assert: {a}")

    print(f"\nshared={len(shared)}")
    print(f"only-in-copy={sorted(set(copy) - set(home))}")
    print(f"only-in-home={sorted(set(home) - set(copy))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
