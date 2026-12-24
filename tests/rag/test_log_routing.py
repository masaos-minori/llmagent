"""INFO records of the plain rag loggers reach the entry script's log handlers."""

from __future__ import annotations

import importlib
import logging
from collections.abc import Iterator

import pytest


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@pytest.fixture
def restore_rag_logger() -> Iterator[None]:
    package = logging.getLogger("rag")
    handlers, level = list(package.handlers), package.level
    yield
    package.handlers[:] = handlers
    package.setLevel(level)


@pytest.mark.parametrize(
    ("entry_module", "source_logger"),
    [
        ("rag.ingestion.crawler", "rag.ingestion.orchestrator"),
        ("mcp_servers.rag_pipeline.rag_pipeline_server", "rag.repository"),
    ],
)
def test_info_records_reach_entry_log(
    entry_module: str, source_logger: str, restore_rag_logger: None
) -> None:
    module = importlib.import_module(entry_module)
    capture = _Capture()
    module.logger.addHandler(capture)
    try:
        module._route_package_logs()
        logging.getLogger(source_logger).info("routed record")
    finally:
        module.logger.removeHandler(capture)
    assert capture.messages == ["routed record"]
