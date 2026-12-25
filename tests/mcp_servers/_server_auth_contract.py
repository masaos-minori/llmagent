"""tests/mcp_servers/_server_auth_contract.py

Shared server-auth contract assertions for the `tests/mcp_servers/**/test_*_server_auth.py`
drivers (github-mcp, shell-mcp). Each driver passes its own module name, environment
variable, and token fixture value, so every driver keeps asserting its own server's
contract; only the shared bodies live here.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
_SCRIPTS = _REPO / "scripts"

_APP_SCRIPT = """
import json
import sys
from importlib import import_module

from fastapi.testclient import TestClient

mod = import_module(sys.argv[1])
client = TestClient(mod.app, client=("127.0.0.1", 50000), raise_server_exceptions=False)
good = {"Authorization": "Bearer " + sys.argv[2]}
wrong = {"Authorization": "Bearer some-other-token"}
call = {"name": "no_such_tool", "args": {}}
print(json.dumps({
    "tools_without_token": client.get("/v1/tools").status_code,
    "tools_wrong_token": client.get("/v1/tools", headers=wrong).status_code,
    "tools_good_token": client.get("/v1/tools", headers=good).status_code,
    "health_without_token": client.get("/health").status_code,
    "health_wrong_token": client.get("/health", headers=wrong).status_code,
    "health_good_token_is_401": client.get("/health", headers=good).status_code == 401,
    "call_without_token": client.post("/v1/call_tool", json=call).status_code,
    "call_good_token_is_401": client.post("/v1/call_tool", headers=good, json=call).status_code == 401,
}))
"""


def run_python_with_token(
    args: Sequence[str], *, env_var: str, token: str | None
) -> subprocess.CompletedProcess[str]:
    """Run python in a separate interpreter with the server variable set, empty, or unset."""
    env = {**os.environ, "PYTHONPATH": str(_SCRIPTS)}
    if token is None:
        env.pop(env_var, None)
    else:
        env[env_var] = token
    return subprocess.run(
        [sys.executable, *args],
        env=env,
        cwd=str(_SCRIPTS),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def assert_non_empty_token_imports(module: str, env_var: str, token: str) -> None:
    """A non-empty token lets the server module import (fail-closed startup, happy path)."""
    assert (
        run_python_with_token(
            ["-c", f"import {module}"], env_var=env_var, token=token
        ).returncode
        == 0
    )


def assert_unset_variable_fails_fast(module: str, env_var: str) -> None:
    """An unset token variable makes the import fail with ValueError naming the variable."""
    proc = run_python_with_token(
        ["-c", f"import {module}"], env_var=env_var, token=None
    )
    assert proc.returncode != 0
    assert "ValueError" in proc.stderr
    assert env_var in proc.stderr


def assert_requests_require_the_token(module: str, env_var: str, token: str) -> None:
    """Every HTTP route of the real app answers 401 without the token, 200 with it."""
    proc = run_python_with_token(
        ["-c", _APP_SCRIPT, module, token], env_var=env_var, token=token
    )
    assert proc.returncode == 0, proc.stderr[-500:]
    codes = json.loads(proc.stdout.strip().splitlines()[-1])
    assert codes == {
        "tools_without_token": 401,
        "tools_wrong_token": 401,
        "tools_good_token": 200,
        "health_without_token": 401,
        "health_wrong_token": 401,
        "health_good_token_is_401": False,
        "call_without_token": 401,
        "call_good_token_is_401": False,
    }
