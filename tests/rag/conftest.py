"""Shared fixtures for the RAG tests."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def _restore_rag_package_logger() -> Iterator[None]:
    """Undo the handler wiring a CLI `main()` leaves on the "rag" package logger.

    The entry scripts set that logger to INFO, which would drop the DEBUG records
    later tests capture.
    """
    package = logging.getLogger("rag")
    handlers, level = list(package.handlers), package.level
    yield
    package.handlers[:] = handlers
    package.setLevel(level)
