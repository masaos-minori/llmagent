"""tests/tools/test_generate_mcp_inventory.py
Tests for tools/generate_mcp_inventory.py: the config-to-inventory mapping and the
JSON and CSV output shapes (toolcov001 REQ-004;
issues/20261225-072351_toolcov001_four-untested-tools-lack.md).

`build_agent_config` is replaced in the tool module's namespace by a fixture config,
so no configuration file is read.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from shared.mcp_config import McpServerConfig, StartupMode, TransportType

import tools.generate_mcp_inventory as tool


def _cfg() -> SimpleNamespace:
    servers = {
        "files": McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:9001",
            auth_token="t",
            startup_mode=StartupMode.PERSISTENT,
            cmd=["python", "-m", "files"],
        ),
        "off": McpServerConfig(
            transport=TransportType.HTTP,
            url="http://127.0.0.1:9002",
            auth_token="t",
            startup_mode=StartupMode.NONE,
        ),
    }
    return SimpleNamespace(mcp=SimpleNamespace(mcp_servers=servers))


@pytest.fixture()
def inventory(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    monkeypatch.setattr(tool, "build_agent_config", _cfg)
    return tool.generate_inventory()


class TestGenerateInventory:
    def test_enabled_http_server_carries_url_and_joined_cmd(
        self, inventory: list[dict]
    ) -> None:
        entry = inventory[0]
        assert entry == {
            "name": "files",
            "transport": TransportType.HTTP.value,
            "startup_mode": StartupMode.PERSISTENT.value,
            "url": "http://127.0.0.1:9001",
            "cmd": "python; -m; files",
            "status": "enabled",
        }

    def test_startup_mode_none_is_disabled_with_empty_cmd(
        self, inventory: list[dict]
    ) -> None:
        entry = inventory[1]
        assert entry["status"] == "disabled"
        assert entry["cmd"] == ""


class TestOutputs:
    def test_json_is_indent_two_array_with_trailing_newline(
        self, inventory: list[dict], capsys: pytest.CaptureFixture[str]
    ) -> None:
        tool.output_json(inventory)
        out = capsys.readouterr().out
        assert out.endswith("]\n")
        assert out == json.dumps(inventory, indent=2, ensure_ascii=False) + "\n"

    def test_csv_header_comes_from_the_entry_keys(
        self, inventory: list[dict], capsys: pytest.CaptureFixture[str]
    ) -> None:
        tool.output_csv(inventory)
        lines = capsys.readouterr().out.splitlines()
        assert lines[0] == "name,transport,startup_mode,url,cmd,status"
        assert len(lines) == 3

    def test_csv_prints_nothing_for_an_empty_inventory(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        tool.output_csv([])
        assert capsys.readouterr().out == ""
