"""tests/mcp_servers/test_posture_gate_characterization.py — pins for the ten server posture gates and the shared helper."""

from __future__ import annotations

import importlib
import logging
import sys
from types import ModuleType, SimpleNamespace
from typing import Any, cast

import pytest
from mcp_servers.dispatch import DispatchResult
from mcp_servers.server import MCPServer
from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_CONFIG_INVALID,
    SecurityCheckResult,
    SecurityCheckStatus,
)
from shared.security.startup_flow import enforce_posture_gate

from tests.mcp_servers._server_inventory import (
    assert_table_covers_inventory,
    server_modules,
)

# Pinned characterization data: the label each server's posture gate logs. It stays literal
# (deriving it from the class would make the pin tautological) and is keyed by module.
_LABELS = {
    "mcp_servers.git.git_server": "git-mcp",
    "mcp_servers.shell.shell_server": "shell-mcp",
    "mcp_servers.mdq.mdq_server": "mdq-mcp",
    "mcp_servers.file.read_server": "file-read-mcp",
    "mcp_servers.file.write_server": "file-write-mcp",
    "mcp_servers.file.delete_server": "file-delete-mcp",
    "mcp_servers.rag_pipeline.rag_pipeline_server": "rag-pipeline-mcp",
    "mcp_servers.github.github_server": "github-mcp",
    "mcp_servers.cicd.cicd_server": "cicd-mcp",
    "mcp_servers.web_search.web_search_server": "web-search-mcp",
}
# A server without a label yields a failing case rather than a collection error.
_SERVERS = [(module, _LABELS.get(module, "")) for module in server_modules()]


def test_label_table_covers_every_server() -> None:
    assert_table_covers_inventory(_LABELS, "_LABELS")


_PIN_CHECK_ID = "gate.characterization"
_GATE_MARK = "refusing to bind"
_HELPER_LOGGER_NAME = "posture_gate.characterization.helper"


def _pin_record() -> SecurityCheckResult:
    """Build the one FAILED check the pinned gate must render."""
    return SecurityCheckResult(
        check_id=_PIN_CHECK_ID,
        status=SecurityCheckStatus.FAILED,
        reason_code=REASON_CONFIG_INVALID,
        message="pin",
    )


def _expected_line(label: str, failed: str) -> str:
    """The exact rendered gate line, em dash and spacing included (mcpsrvrev001 AC-5)."""
    return f"{label}: security posture FAILED ({failed}) — {_GATE_MARK}"


def _gate_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Gate refusal messages captured for the current test, in order."""
    return [
        record.getMessage()
        for record in caplog.records
        if _GATE_MARK in record.getMessage()
    ]


def _import_server(module_name: str, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Import the server module and re-enable the propagation its Logger constructor disabled."""
    module = importlib.import_module(module_name)
    monkeypatch.setattr(logging.getLogger(module_name), "propagate", True)
    return module


def _helper_logger() -> logging.Logger:
    """A stdlib logger for the helper-level pins; propagation is the logging default."""
    logger = logging.getLogger(_HELPER_LOGGER_NAME)
    logger.propagate = True
    return logger


@pytest.mark.parametrize(("module_name", "label"), _SERVERS)
def test_failed_posture_exits_with_the_server_line(
    module_name: str,
    label: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Each server gate exits 1 and logs its own label with the failed check ids and reasons."""
    module = _import_server(module_name, monkeypatch)
    monkeypatch.setattr(
        module,
        "_security_posture",
        SimpleNamespace(validated=False, checks=(_pin_record(),)),
    )

    with pytest.raises(SystemExit) as excinfo:
        module._enforce_posture_gate()

    assert excinfo.value.code == 1
    assert _gate_lines(caplog) == [
        _expected_line(label, f"{_PIN_CHECK_ID}:{REASON_CONFIG_INVALID}")
    ]


@pytest.mark.parametrize(("module_name", "label"), _SERVERS)
def test_validated_posture_returns_silently(
    module_name: str,
    label: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A validated posture lets each server gate return None without logging a refusal."""
    module = _import_server(module_name, monkeypatch)
    monkeypatch.setattr(
        module, "_security_posture", SimpleNamespace(validated=True, checks=())
    )

    assert module._enforce_posture_gate() is None
    assert _gate_lines(caplog) == []


def test_helper_failed_posture_exits_with_the_line(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The shared helper logs the label it is given and exits 1 (mcpsrvrev001 REQ-001)."""
    with pytest.raises(SystemExit) as excinfo:
        enforce_posture_gate(
            cast("Any", SimpleNamespace(validated=False, checks=(_pin_record(),))),
            cast("Any", _helper_logger()),
            "unit-mcp",
        )

    assert excinfo.value.code == 1
    assert _gate_lines(caplog) == [
        _expected_line("unit-mcp", f"{_PIN_CHECK_ID}:{REASON_CONFIG_INVALID}")
    ]


def test_helper_validated_posture_returns_silently(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The shared helper short-circuits on validated=True and logs no refusal."""
    # Read through Any: the shared helper is annotated -> None.
    gate: Any = enforce_posture_gate
    assert (
        gate(
            cast("Any", SimpleNamespace(validated=True, checks=())),
            cast("Any", _helper_logger()),
            "unit-mcp",
        )
        is None
    )
    assert _gate_lines(caplog) == []


def test_helper_joins_only_failed_checks(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """WARNING-status checks stay out of the joined failure list the helper renders."""
    checks = (
        SecurityCheckResult(
            check_id="gate.warning",
            status=SecurityCheckStatus.WARNING,
            reason_code=REASON_ALLOWLIST_EMPTY,
            message="pin",
        ),
        _pin_record(),
    )

    with pytest.raises(SystemExit) as excinfo:
        enforce_posture_gate(
            cast("Any", SimpleNamespace(validated=False, checks=checks)),
            cast("Any", _helper_logger()),
            "unit-mcp",
        )

    assert excinfo.value.code == 1
    assert _gate_lines(caplog) == [
        _expected_line("unit-mcp", f"{_PIN_CHECK_ID}:{REASON_CONFIG_INVALID}")
    ]


class _NoGateServer(MCPServer):
    """Minimal server whose app_module points at a gated-namespace module with no gate."""

    server_name = "gate-characterization-test"
    server_version = "1.0"
    http_host = "127.0.0.1"
    http_port = 9999
    app_module = "mcp_servers.gate_characterization_no_gate:app"
    mcp_tools: list[Any] = []

    async def dispatch(self, name: str, args: dict) -> DispatchResult:
        return DispatchResult("noop", False)


def test_module_without_gate_refuses_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A module in the gated namespace that defines no gate is refused fail-closed."""
    monkeypatch.setitem(
        sys.modules,
        "mcp_servers.gate_characterization_no_gate",
        ModuleType("mcp_servers.gate_characterization_no_gate"),
    )

    with pytest.raises(RuntimeError, match="defines no _enforce_posture_gate"):
        _NoGateServer()._enforce_startup_posture_gate()
