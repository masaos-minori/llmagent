"""The `python -m eventbus.app` entry point must emit INFO audit records."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"

# A subprocess: pytest installs root handlers, which would mask a missing setup.
_PROGRAM = """
import types
import uvicorn
from eventbus import app
from eventbus.audit import log_privileged_action

app.load_config = lambda path: types.SimpleNamespace(host="127.0.0.1", port=8015)
uvicorn.Server.run = lambda self: None
try:
    app._main()
except SystemExit:
    pass
log_privileged_action(
    consumer_id="",
    actor="system",
    route="startup",
    target="baseline",
    request_id="r1",
)
"""


def test_entry_point_outputs_info_audit_records() -> None:
    result = subprocess.run(
        [sys.executable, "-c", _PROGRAM],
        env={"PYTHONPATH": str(_SCRIPTS)},
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    assert "eventbus.audit" in result.stderr
    assert '"request_id":"r1"' in result.stderr
