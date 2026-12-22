"""tests/mcp_servers/test_port_agreement.py
A server's `http_port` in code and the port of its `[mcp_servers.<key>]` `url` in
`config/agent.toml` must agree.

The agent reaches a subprocess server through the `url` of its section, and the server binds
the `http_port` its class declares; two numbers that drift apart fail only at runtime. The
section key is the config file stem (`own_config_file` without `_mcp_server.toml`), the same
rule `tests/mcp_servers/test_server_key_declaration.py` enforces. The check reads the
repository `config/agent.toml` only, and writes no port number into any document.

The comparison is one pure function over plain data that returns three finding lists, so the
negative tests run it on synthetic inputs and never edit a shipped file.

Source plan: plans/done/20261222-221500_mcpconv003_port-agreement-check.md.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from urllib.parse import urlparse

import pytest

from tests.mcp_servers._server_inventory import discovered_servers

pytestmark = pytest.mark.contract

_AGENT_CFG = Path(__file__).resolve().parents[2] / "config" / "agent.toml"
_CONFIG_SUFFIX = "_mcp_server.toml"

# section key -> (server module, http_port in code)
CodePorts = dict[str, tuple[str, int]]


def section_key(own_config_file: str) -> str | None:
    """Return the `agent.toml` section key of a config file name, or None without the suffix."""
    if not own_config_file.endswith(_CONFIG_SUFFIX):
        return None
    return own_config_file.removesuffix(_CONFIG_SUFFIX)


def url_port(section: object) -> int | None:
    """Return the port of `section["url"]`, or None when the section has no usable one."""
    if not isinstance(section, dict):
        return None
    url = section.get("url")
    if not isinstance(url, str):
        return None
    try:
        return urlparse(url).port
    except ValueError:
        return None


def port_findings(
    code_ports: CodePorts, sections: dict[str, object]
) -> tuple[list[str], list[str], list[str]]:
    """Return `(mismatches, servers without a section, sections without a server)`."""
    mismatches: list[str] = []
    no_section: list[str] = []
    for key, (module, code_port) in sorted(code_ports.items()):
        if key not in sections:
            no_section.append(f"{module}: no [mcp_servers.{key}] section in agent.toml")
            continue
        toml_port = url_port(sections[key])
        if toml_port is None:
            mismatches.append(
                f"{module}: http_port {code_port} in code but "
                f"[mcp_servers.{key}] has no usable url port in agent.toml"
            )
        elif toml_port != code_port:
            mismatches.append(
                f"{module}: http_port {code_port} in code but {toml_port} in "
                f"agent.toml [mcp_servers.{key}]"
            )
    no_server = [
        f"[mcp_servers.{key}]: no server class declares this key"
        for key in sorted(set(sections) - set(code_ports))
    ]
    return mismatches, no_section, no_server


def assert_ports_agree(code_ports: CodePorts, sections: dict[str, object]) -> None:
    """Fail with one message that lists every finding under its own heading."""
    mismatches, no_section, no_server = port_findings(code_ports, sections)
    parts = []
    if mismatches:
        parts.append("port mismatches:\n  " + "\n  ".join(mismatches))
    if no_section:
        parts.append("servers without a section:\n  " + "\n  ".join(no_section))
    if no_server:
        parts.append("sections without a server:\n  " + "\n  ".join(no_server))
    assert not parts, "\n".join(parts)


def shipped_code_ports() -> CodePorts:
    """Build the code-side map from the discovered servers.

    A config file name without the suffix cannot name a section, so it is recorded under a key
    no section can have; the server then shows up as a finding that names its module.
    """
    ports: CodePorts = {}
    for meta in discovered_servers():
        key = section_key(meta.own_config_file)
        ports[
            key if key is not None else f"<bad config name {meta.own_config_file}>"
        ] = (
            meta.module,
            meta.http_port,
        )
    return ports


def _shipped_sections() -> dict[str, object]:
    with _AGENT_CFG.open("rb") as handle:
        sections: dict[str, object] = tomllib.load(handle)["mcp_servers"]
    return sections


def test_shipped_ports_agree() -> None:
    assert_ports_agree(shipped_code_ports(), _shipped_sections())


def test_ten_servers_are_compared() -> None:
    assert len(shipped_code_ports()) == 10


_CODE: CodePorts = {"alpha": ("mcp_servers.alpha.alpha_server", 8100)}
_URL = {"url": "http://127.0.0.1:8100"}


def test_matching_synthetic_pair_passes() -> None:
    assert_ports_agree(_CODE, {"alpha": _URL})


def test_mismatched_port_names_server_and_both_ports() -> None:
    with pytest.raises(AssertionError) as excinfo:
        assert_ports_agree(_CODE, {"alpha": {"url": "http://127.0.0.1:8101"}})
    message = str(excinfo.value)
    assert "mcp_servers.alpha.alpha_server" in message
    assert "8100" in message
    assert "8101" in message


def test_server_without_a_section_is_a_separate_finding() -> None:
    mismatches, no_section, no_server = port_findings(_CODE, {})
    assert (mismatches, no_server) == ([], [])
    assert len(no_section) == 1
    assert "mcp_servers.alpha.alpha_server" in no_section[0]


def test_section_without_a_server_is_a_separate_finding() -> None:
    mismatches, no_section, no_server = port_findings(
        _CODE, {"alpha": _URL, "orphan": {"url": "http://127.0.0.1:8200"}}
    )
    assert (mismatches, no_section) == ([], [])
    assert len(no_server) == 1
    assert "orphan" in no_server[0]


def test_both_unmatched_kinds_appear_under_their_own_headings() -> None:
    with pytest.raises(AssertionError) as excinfo:
        assert_ports_agree(_CODE, {"orphan": _URL})
    message = str(excinfo.value)
    assert "servers without a section:" in message
    assert "sections without a server:" in message


@pytest.mark.parametrize(
    "section",
    [
        {},
        {"url": 8100},
        {"url": "http://127.0.0.1"},
        {"url": "http://127.0.0.1:notaport"},
        "not a table",
    ],
)
def test_section_without_a_usable_url_is_a_finding(section: object) -> None:
    mismatches, no_section, no_server = port_findings(_CODE, {"alpha": section})
    assert len(mismatches) == 1
    assert "no usable url port" in mismatches[0]
    assert (no_section, no_server) == ([], [])


def test_config_name_without_the_suffix_names_the_server() -> None:
    assert section_key("alpha.toml") is None
    assert section_key("alpha_mcp_server.toml") == "alpha"
    code = {"<bad config name alpha.toml>": ("mcp_servers.alpha.alpha_server", 8100)}
    _, no_section, _ = port_findings(code, {})
    assert "mcp_servers.alpha.alpha_server" in no_section[0]
