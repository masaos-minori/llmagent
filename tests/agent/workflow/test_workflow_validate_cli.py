"""tests/agent/workflow/test_workflow_validate_cli.py

Contract pins for the deploy-time CLI `agent.workflow.validate` (wfval001, REQ-002;
issues/20261225-072351_wfval001_workflow-validate-cli-entry.md).
Four deploy scripts branch on its exit code and on the message shapes below, so
a change to either is a deploy-visible contract change. `main()` runs in-process
with a patched `sys.argv`; no agent, MCP, or LLM service starts.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from agent.workflow.validate import main

pytestmark = pytest.mark.contract

_SHIPPED = (
    Path(__file__).parent.parent.parent.parent / "config" / "workflows" / "default.json"
)


def _run(monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    monkeypatch.setattr(sys, "argv", ["validate", *args])
    return main()


def test_shipped_definition_exits_zero_with_ok_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, str(_SHIPPED)) == 0
    out = capsys.readouterr().out
    assert f"OK: {_SHIPPED} is a valid workflow definition" in out


def test_invalid_definition_exits_one_with_fatal_message(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": "1"}))
    assert _run(monkeypatch, str(bad)) == 1
    err = capsys.readouterr().err
    assert "[fatal] Invalid workflow definition" in err
    assert str(bad) in err
    assert "missing required key: 'name'" in err


def test_missing_file_exits_one_with_not_found_text(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    missing = tmp_path / "absent.json"
    assert _run(monkeypatch, str(missing)) == 1
    err = capsys.readouterr().err
    assert "[fatal] Invalid workflow definition" in err
    assert "workflow file not found" in err


def test_print_metadata_lists_name_version_and_stages(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, str(_SHIPPED), "--print-metadata") == 0
    out = capsys.readouterr().out
    assert "Name     : " in out
    assert "Version  : " in out
    assert "Stages   : plan, execute, verify" in out
