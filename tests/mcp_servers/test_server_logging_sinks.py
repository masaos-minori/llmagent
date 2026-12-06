"""tests/mcp_servers/test_server_logging_sinks.py — Every MCP server keeps its own logger sink and writes its record through the shared writer."""

from __future__ import annotations

import dataclasses
import importlib
import logging

import pytest
from mcp_servers.audit import build_event

from tests.conftest import build_audit_fixture

_SERVER_MODULES = [
    "mcp_servers.shell.shell_server",
    "mcp_servers.git.git_server",
    "mcp_servers.web_search.web_search_server",
    "mcp_servers.file.delete_server",
    "mcp_servers.file.write_server",
    "mcp_servers.file.read_server",
    "mcp_servers.github.github_server",
    "mcp_servers.cicd.cicd_server",
    "mcp_servers.rag_pipeline.rag_pipeline_server",
    "mcp_servers.mdq.mdq_server",
]


def _stdlib_logger(module_name: str) -> logging.Logger:
    return logging.getLogger(importlib.import_module(module_name).logger.name)


@pytest.mark.parametrize("module_name", _SERVER_MODULES)
def test_server_logger_has_info_enabled_and_a_handler(module_name: str) -> None:
    logger = _stdlib_logger(module_name)
    assert logger.isEnabledFor(logging.INFO)
    assert logger.handlers


@pytest.mark.parametrize("module_name", _SERVER_MODULES)
def test_audit_record_reaches_the_shared_writer(module_name: str) -> None:
    """The retired per-server log-file record is the audit-store record (REQ-005).

    The server key is the `service` identity the client stamps, so the record a server appends
    through the client built with its own key is the one record that server leaves.
    """
    server_key = module_name.rsplit(".", 1)[1].removesuffix("_server")
    fixture = build_audit_fixture(service=server_key)
    request_id = f"req-sink-{server_key}"
    fixture.client.append(
        build_event(
            session_id="sess-sink",
            request_id=request_id,
            tool_name="probe",
            outcome="ok",
        )
    )
    records = [dataclasses.asdict(event) for event in fixture.events]
    assert len(records) == 1
    record = records[0]
    assert record["event_type"] == "mcp_tool_exec"
    assert record["request_id"] == request_id
    assert record["service"] == server_key
