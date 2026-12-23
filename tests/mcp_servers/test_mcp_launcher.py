"""tests/mcp_servers/test_mcp_launcher.py — Static discovery and launch order of scripts/mcp_launcher.py."""

from __future__ import annotations

import os
import subprocess  # nosec B404 — fixed argv, no shell
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import mcp_launcher
import pytest

_SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
_EXPECTED_KEYS = {
    "cicd",
    "file-delete",
    "file-read",
    "file-write",
    "git",
    "github",
    "mdq",
    "rag-pipeline",
    "shell",
    "web-search",
}


def test_static_scan_finds_the_ten_servers() -> None:
    registry = mcp_launcher.discover_server_metadata()
    assert set(registry) == _EXPECTED_KEYS
    shell = registry["shell"]
    assert shell.module == "mcp_servers.shell.shell_server"
    assert shell.class_name == "ShellMCPServer"
    assert shell.own_config_file == "shell_mcp_server.toml"
    assert shell.http_port == 8009


def _scan_synthetic_servers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    files: dict[str, str],
) -> dict[str, mcp_launcher.ServerMeta]:
    """Write synthetic server files under tmp_path and scan them with the launcher."""
    servers_dir = tmp_path / "mcp_servers"
    for rel, text in files.items():
        target = servers_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    monkeypatch.setattr(mcp_launcher, "_SCRIPTS_DIR", tmp_path)
    monkeypatch.setattr(mcp_launcher, "_SERVERS_DIR", servers_dir)
    return mcp_launcher.discover_server_metadata()


def test_static_scan_resolves_same_file_constant_server_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    registry = _scan_synthetic_servers(
        tmp_path,
        monkeypatch,
        {
            "constname/const_server.py": (
                'SERVER_NAME = "const-mcp"\n\n'
                "class ConstServer(MCPServer):\n"
                "    server_name = SERVER_NAME\n"
                '    server_key = "const"\n'
                "    http_port = 9101\n"
                '    own_config_file = "const_mcp_server.toml"\n'
            )
        },
    )
    meta = registry["const"]
    assert meta.module == "mcp_servers.constname.const_server"
    assert meta.class_name == "ConstServer"
    assert meta.http_port == 9101


def test_static_scan_resolves_imported_constant_server_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Mirrors the web_search chain: models owns the name, the server aliases it.
    registry = _scan_synthetic_servers(
        tmp_path,
        monkeypatch,
        {
            "aliasmod/models.py": 'WEB_SEARCH_SERVER_NAME: str = "alias-mcp"\n',
            "aliasmod/alias_server.py": (
                "from mcp_servers.aliasmod.models import WEB_SEARCH_SERVER_NAME\n\n"
                "SERVER_NAME = WEB_SEARCH_SERVER_NAME\n\n"
                "class AliasServer(MCPServer):\n"
                "    server_name = SERVER_NAME\n"
                "    http_port = 9102\n"
                '    own_config_file = "alias_mcp_server.toml"\n'
            ),
        },
    )
    meta = registry["alias"]
    assert meta.module == "mcp_servers.aliasmod.alias_server"
    assert meta.class_name == "AliasServer"


def test_static_scan_resolves_imported_constant_own_config_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    registry = _scan_synthetic_servers(
        tmp_path,
        monkeypatch,
        {
            "cfgmod/models.py": 'CFG_OWN_CONFIG_FILE: str = "cfg_mcp_server.toml"\n',
            "cfgmod/cfg_server.py": (
                "from mcp_servers.cfgmod.models import CFG_OWN_CONFIG_FILE\n\n"
                "class CfgServer(MCPServer):\n"
                '    server_name = "cfg-mcp"\n'
                "    http_port = 9104\n"
                "    own_config_file = CFG_OWN_CONFIG_FILE\n"
            ),
        },
    )
    assert registry["cfg"].own_config_file == "cfg_mcp_server.toml"


def test_static_scan_skips_unresolved_name_server_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    registry = _scan_synthetic_servers(
        tmp_path,
        monkeypatch,
        {
            "badmod/bad_server.py": (
                "class BadServer(MCPServer):\n"
                "    server_name = NOT_DEFINED_ANYWHERE\n"
                '    server_key = "bad"\n'
                "    http_port = 9103\n"
                '    own_config_file = "bad_mcp_server.toml"\n'
            )
        },
    )
    assert registry == {}


def test_list_imports_no_server_module() -> None:
    env = {key: os.environ[key] for key in ("PATH", "HOME") if key in os.environ}
    env["PYTHONPATH"] = str(_SCRIPTS)
    script = (
        "import sys, runpy\n"
        "sys.argv = ['mcp_launcher', '--list']\n"
        "runpy.run_path('scripts/mcp_launcher.py', run_name='__main__')\n"
        "bad = [m for m in sys.modules if m.startswith('mcp_servers.') and m.endswith('_server')]\n"
        "print('IMPORTED', bad)\n"
    )
    result = subprocess.run(  # nosec B603 — fixed argv, no shell
        [sys.executable, "-c", script],
        env=env,
        cwd=_SCRIPTS.parent,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "IMPORTED []" in result.stdout


def test_launch_restricts_config_before_importing_only_the_chosen_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[str] = []
    instance = MagicMock()
    fake_cls = MagicMock(return_value=instance)
    fake_module = SimpleNamespace(ShellMCPServer=fake_cls)

    def _import(name: str) -> SimpleNamespace:
        order.append(f"import:{name}")
        return fake_module

    monkeypatch.setattr(sys, "argv", ["mcp_launcher", "shell"])
    with (
        patch.object(mcp_launcher, "port_is_responding", return_value=False),
        patch.object(
            mcp_launcher.ConfigLoader,
            "restrict_to",
            side_effect=lambda name: order.append(f"restrict:{name}"),
        ),
        patch.object(mcp_launcher.importlib, "import_module", side_effect=_import),
    ):
        mcp_launcher.main()
    assert order == [
        "restrict:shell_mcp_server.toml",
        "import:mcp_servers.shell.shell_server",
    ]
    instance.run_http.assert_called_once_with()


def test_unknown_key_exits_with_status_1(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["mcp_launcher", "nope"])
    with pytest.raises(SystemExit) as excinfo:
        mcp_launcher.main()
    assert excinfo.value.code == 1


def test_running_server_blocks_launch_unless_forced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["mcp_launcher", "shell"])
    with (
        patch.object(mcp_launcher, "port_is_responding", return_value=True),
        pytest.raises(SystemExit) as excinfo,
    ):
        mcp_launcher.main()
    assert excinfo.value.code == 1
