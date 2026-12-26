"""scripts/entrypoints/dispatch.py — entry function and import check for all programs.

Usage:
    dispatch.py <program> [args...]
    dispatch.py --check-imports
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence
from pathlib import Path

from entrypoints import llmctl, programs


def run(program: str, args: Sequence[str]) -> int:
    """Run `program` with `args` and return its exit code; unknown names give 2."""
    if program == "llmctl":
        return llmctl.main(args)
    if program in programs.PROGRAMS:
        return programs.run_program(program, args)
    sys.stderr.write(f"entrypoints: unknown program {program!r}\n")
    return 2


def launch(argv: Sequence[str]) -> int:
    """Entry for the launcher stub: `[invocation path, *args]`.

    A compiled module finds `config/` and `registry/` from `sys.argv[0]` at
    import, so the full path is set and `shared.runtime_paths` is imported before
    a program can rewrite `sys.argv`.
    """
    sys.argv = list(argv)
    importlib.import_module("shared.runtime_paths")
    return run(Path(argv[0]).name, argv[1:])


def _targets() -> list[str]:
    return list(dict.fromkeys((*programs.import_targets(), *llmctl.import_targets())))


def check_imports() -> list[str]:
    """Import every target of both tables; return one line per failed module."""
    failures: list[str] = []
    for module in _targets():
        try:
            importlib.import_module(module)
        except Exception as exc:  # noqa: BLE001 — report every broken module in one run
            failures.append(f"{module}: {type(exc).__name__}: {exc}")
    return failures


def main(argv: Sequence[str] | None = None) -> int:
    """`[program, *args]` or `--check-imports`; returns the exit code."""
    values = list(sys.argv[1:] if argv is None else argv)
    if not values:
        sys.stderr.write("usage: <program> [args...] | --check-imports\n")
        return 2
    if values[0] != "--check-imports":
        return run(values[0], values[1:])
    failures = check_imports()
    total = len(_targets())
    for line in failures:
        sys.stderr.write(f"{line}\n")
    if failures:
        sys.stdout.write(
            f"entrypoints: {len(failures)} of {total} modules failed to import\n"
        )
        return 1
    sys.stdout.write(f"entrypoints: {total} modules import cleanly\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
