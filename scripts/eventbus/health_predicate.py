"""scripts/eventbus/health_predicate.py — CLI: decide Event Bus readiness from a /health response body on stdin.

Exit 0 only when the JSON body reports both ``liveness`` and ``readiness`` as true.
A malformed body or a missing field is not ready (exit 1). Used by
deploy/setup_services.sh through the llmctl binary.
"""

from __future__ import annotations

import sys

import orjson


def is_ready(body: bytes) -> bool:
    """Return True when the body carries liveness and readiness both true."""
    try:
        data = orjson.loads(body)
    except orjson.JSONDecodeError:
        return False
    return (
        isinstance(data, dict)
        and data.get("liveness") is True
        and data.get("readiness") is True
    )


def main() -> int:
    """Read stdin and return the process exit code."""
    return 0 if is_ready(sys.stdin.buffer.read()) else 1


if __name__ == "__main__":
    sys.exit(main())
