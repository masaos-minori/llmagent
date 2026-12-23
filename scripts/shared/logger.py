#!/usr/bin/env python3
"""scripts/shared/logger.py

Shared logging setup. `Logger` is the entry-point logging port and the port
for modules whose records must persist in that process's log file; construct
it with the shared path constants (`AGENT_LOG_PATH` for the agent process,
`server_log_path` for MCP servers). The agent process configures no root
logging handler. Library modules that do not own a process log file use
`logging.getLogger(__name__)`. The decision record is
docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md.

Usage (entry points and log-file-owning modules):
    logger = Logger(__name__, AGENT_LOG_PATH)

Library modules that do not own a process log file:
    logger = logging.getLogger(__name__)

Structured log (JSON-lines):
    logger = Logger(__name__, "/opt/llm/logs/agent.log", structured_log=True)
    logger.set_context(turn_id="abc", session_id="1")
    logger.clear_context()
"""

import logging
import os
import re
import sys
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from shared.json_utils import dumps as _json_dumps

_fallback_logger = logging.getLogger("shared.logger.fallback")
if not _fallback_logger.handlers:
    _fallback_logger.addHandler(logging.StreamHandler(sys.stderr))
    _fallback_logger.setLevel(logging.WARNING)

_BEARER_RE = re.compile(r"Bearer\s+\S+")
_SECRET_VALUES: set[str] = set()


def _redact(text: str) -> str:
    """Redact Bearer headers and registered secret values from *text*."""
    text = _BEARER_RE.sub("Bearer ***REDACTED***", text)
    for secret in _SECRET_VALUES:
        text = text.replace(secret, "***REDACTED***")
    return text


# Test-only override: when set, log files requested under the production log
# directory are written under this directory instead. Production processes never
# set it, so their behavior is unchanged.
LOG_DIR_ENV = "LLMAGENT_LOG_DIR"
_PRODUCTION_LOG_PREFIX = "/opt/llm/logs/"

# The production agent log path the startup modules pass to Logger.
AGENT_LOG_PATH = "/opt/llm/logs/agent.log"


def server_log_path(name: str) -> str:
    """Build the production log path for a server log stem.

    name is the server's log stem (for example "shell-mcp"). The LLMAGENT_LOG_DIR
    redirect stays in Logger via _apply_log_dir_override; this function only
    composes the production path from the module-private prefix.
    """
    return f"{_PRODUCTION_LOG_PREFIX}{name}.log"


def _apply_log_dir_override(log_file: str) -> str:
    """Redirect a /opt/llm/logs/ path into LLMAGENT_LOG_DIR when that variable is set.

    Returns ``log_file`` unchanged when the variable is empty or the path is not
    under the production log directory. Only the test configuration sets the
    variable.
    """
    log_dir = os.environ.get(LOG_DIR_ENV)
    if not log_dir or not log_file.startswith(_PRODUCTION_LOG_PREFIX):
        return log_file
    target = Path(log_dir) / log_file[len(_PRODUCTION_LOG_PREFIX) :]
    target.parent.mkdir(parents=True, exist_ok=True)
    return str(target)


def register_secret(value: str) -> None:
    """Register a secret value (e.g. an auth_token) for log redaction."""
    if value:
        _SECRET_VALUES.add(value)


def attach_redaction_filter(logger: logging.Logger) -> None:
    """Attach the _RedactionFilter to a logger so registered secrets are redacted from its output."""
    logger.addFilter(_RedactionFilter())


class _RedactionFilter(logging.Filter):
    """Redacts Bearer-token headers and registered secret values from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Rewrite record.msg with Bearer-header and known-secret values redacted."""
        record.msg = _redact(record.getMessage())
        record.args = ()
        return True


def _require_str(value: object, name: str) -> None:
    """Validate that value is a non-empty string; raises ValueError otherwise."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty str")


class _ContextFilter(logging.Filter):
    """Injects per-turn trace fields into every LogRecord on this logger.

    Uses contextvars.ContextVar so each asyncio task gets its own context,
    preventing field leakage between concurrent coroutines sharing the same logger.
    """

    def __init__(self) -> None:
        """Initialize with an empty context variable."""
        super().__init__()
        self._cv: ContextVar[dict[str, Any]] = ContextVar("_log_context", default={})  # noqa: S603 — log context keys vary by caller

    def set(self, **fields: Any) -> None:
        """Set trace fields into the current context."""
        self._cv.set({k: v for k, v in fields.items() if v is not None})

    def clear(self) -> None:
        """Clear all trace fields from the current context."""
        self._cv.set({})

    def filter(self, record: logging.LogRecord) -> bool:
        """Add trace fields from context to the log record."""
        for k, v in self._cv.get().items():
            setattr(record, k, v)
        return True


class _JsonFormatter(logging.Formatter):
    """Format a LogRecord as a single JSON line for structured log output."""

    _CONTEXT_KEYS = ("turn_id", "session_id", "rag_query_id", "workflow_id", "task_id")

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record as a JSON string with trace fields included."""
        entry: dict[str, Any] = {  # noqa: S603 — log entry keys vary by formatter
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "func": record.funcName,
            "msg": record.getMessage(),
        }
        for key in self._CONTEXT_KEYS:
            val = getattr(record, key, None)
            if val is not None:
                entry[key] = val
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        formatted: str = _json_dumps(entry)
        return _redact(formatted)


class _RedactingFormatter(logging.Formatter):
    """Formatter that applies _redact() to the formatted output by construction."""

    def format(self, record: logging.LogRecord) -> str:
        return _redact(super().format(record))


class Logger:
    """Configure a named logger with a dedicated FileHandler per entry script; propagate=False prevents duplicate output; structured_log=True switches to JSON-lines."""

    _FORMAT = "%(asctime)s %(levelname)s [%(funcName)s] %(message)s"

    def __init__(
        self,
        name: str,
        log_file: str,
        *,
        structured_log: bool = False,
    ) -> None:
        """Initialize the logger with a name, log file path, and optional structured logging mode."""
        _require_str(name, "Logger name")
        _require_str(log_file, "log_file")
        log_file = _apply_log_dir_override(log_file)
        self._logger = logging.getLogger(name)
        self._filter = _ContextFilter()
        self._configure_logger(log_file, structured_log)

    def set_context(self, **fields: Any) -> None:
        """Inject trace fields (turn_id, session_id, rag_query_id) into log records."""
        self._filter.set(**fields)

    def clear_context(self) -> None:
        """Remove all injected trace fields from subsequent log records."""
        self._filter.clear()

    def __getattr__(self, name: str) -> Any:
        """Delegate attribute access to the underlying stdlib logger."""
        return getattr(self._logger, name)

    def _configure_logger(self, log_file: str, structured_log: bool) -> None:
        """Attach FileHandler + StreamHandler and context filter to the named logger."""
        self._logger.addFilter(self._filter)
        self._logger.addFilter(_RedactionFilter())
        if self._logger.handlers:
            return
        formatter: logging.Formatter = (
            _JsonFormatter() if structured_log else _RedactingFormatter(self._FORMAT)
        )
        try:
            fh = logging.FileHandler(log_file)
            fh.setFormatter(formatter)
            self._logger.addHandler(fh)
        except OSError as exc:
            _fallback_logger.warning(
                "Cannot open log file %s: %s — falling back to stream handler only",
                log_file,
                exc,
            )
        sh = logging.StreamHandler(sys.stderr)
        sh.setFormatter(formatter)
        self._logger.addHandler(sh)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False


# Handlers added by enable_debug_handlers, with the level to restore, by logger name.
_debug_handlers: dict[str, tuple[int, list[logging.Handler]]] = {}


def enable_debug_handlers(name: str, log_file: str) -> None:
    """Make DEBUG records under the logger *name* reach *log_file*, redacted.

    Attaches a DEBUG file handler and a WARNING stderr handler (any handler on the
    chain silences the stdlib lastResort handler, so warnings need their own). A
    second call for the same name changes nothing.
    """
    if name in _debug_handlers:
        return
    target = logging.getLogger(name)
    formatter = _RedactingFormatter(Logger._FORMAT)
    handlers: list[logging.Handler] = []
    try:
        fh = logging.FileHandler(_apply_log_dir_override(log_file))
        fh.setLevel(logging.DEBUG)
        handlers.append(fh)
    except OSError as exc:
        _fallback_logger.warning("Cannot open log file %s: %s", log_file, exc)
    sh = logging.StreamHandler(sys.stderr)
    sh.setLevel(logging.WARNING)
    handlers.append(sh)
    for handler in handlers:
        handler.setFormatter(formatter)
        target.addHandler(handler)
    _debug_handlers[name] = (target.level, handlers)
    target.setLevel(logging.DEBUG)


def disable_debug_handlers(name: str) -> None:
    """Undo enable_debug_handlers for *name*; a no-op when it was not enabled."""
    registered = _debug_handlers.pop(name, None)
    if registered is None:
        return
    level, handlers = registered
    target = logging.getLogger(name)
    for handler in handlers:
        target.removeHandler(handler)
        handler.close()
    target.setLevel(level)
