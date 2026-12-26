"""scripts/shared/toml_get.py — CLI: print one top-level string key of a TOML file.

Used by deploy/setup_services.sh through the llmctl binary to read a base URL from
config/agent.toml. A missing key, an unreadable file or a parse error prints nothing
and exits 0, so the caller decides how to treat an empty value.

Usage:
    python -m shared.toml_get <file> <key> [--rstrip-slash]
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path


def read_value(path: Path, key: str, *, rstrip_slash: bool) -> str:
    """Return the value of ``key`` as text, or an empty string on any problem."""
    try:
        with path.open("rb") as handle:
            value = tomllib.load(handle).get(key, "")
    except OSError, tomllib.TOMLDecodeError:
        return ""
    text = value if isinstance(value, str) else ""
    return text.rstrip("/") if rstrip_slash else text


def main(argv: Sequence[str] | None = None) -> int:
    """Print the requested value."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("key")
    parser.add_argument("--rstrip-slash", action="store_true")
    args = parser.parse_args(argv)
    sys.stdout.write(
        f"{read_value(args.path, args.key, rstrip_slash=args.rstrip_slash)}\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
