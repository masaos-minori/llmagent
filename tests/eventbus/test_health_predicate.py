"""tests/eventbus/test_health_predicate.py
Unit tests for the Event Bus readiness predicate used by deploy/setup_services.sh.
"""

import io
import sys
import types

import pytest
from eventbus import health_predicate


@pytest.mark.parametrize(
    ("body", "ready"),
    [
        (b'{"liveness": true, "readiness": true}', True),
        (b'{"liveness": true, "readiness": false}', False),
        (b'{"liveness": true}', False),
        (b'{"liveness": "true", "readiness": true}', False),
        (b"[1, 2]", False),
        (b"not json", False),
        (b"", False),
    ],
)
def test_is_ready(body: bytes, ready: bool) -> None:
    assert health_predicate.is_ready(body) is ready


@pytest.mark.parametrize(
    ("body", "code"), [(b'{"liveness":true,"readiness":true}', 0), (b"x", 1)]
)
def test_main_reads_stdin(
    monkeypatch: pytest.MonkeyPatch, body: bytes, code: int
) -> None:
    fake_stdin = types.SimpleNamespace(buffer=io.BytesIO(body))
    monkeypatch.setattr(sys, "stdin", fake_stdin)
    assert health_predicate.main() == code
