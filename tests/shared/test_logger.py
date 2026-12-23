"""tests/test_logger.py
Unit tests for shared.logger — Logger, _ContextFilter, _JsonFormatter.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import orjson
import pytest
from shared.logger import (
    _PRODUCTION_LOG_PREFIX,
    AGENT_LOG_PATH,
    Logger,
    _ContextFilter,
    _fallback_logger,
    _JsonFormatter,
    _RedactionFilter,
    disable_debug_handlers,
    enable_debug_handlers,
    register_secret,
    server_log_path,
)


class TestContextFilter:
    def test_filter_injects_fields(self) -> None:
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        f = _ContextFilter()
        f.set(turn_id="abc", session_id="1")
        assert f.filter(record) is True
        assert record.turn_id == "abc"
        assert record.session_id == "1"

    def test_set_clears_none_fields(self) -> None:
        f = _ContextFilter()
        f.set(turn_id="abc", session_id=None)
        # None fields should not be stored
        assert "session_id" not in f._cv.get()

    def test_clear_removes_all_fields(self) -> None:
        f = _ContextFilter()
        f.set(turn_id="abc")
        f.clear()
        assert f._cv.get() == {}

    def test_filter_does_not_mutate_record_keys(self) -> None:
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        f = _ContextFilter()
        f.set(extra_field="value")
        assert f.filter(record) is True
        assert hasattr(record, "extra_field")
        assert record.extra_field == "value"


class TestJsonFormatter:
    def test_format_produces_valid_json(self) -> None:
        record = logging.LogRecord("test", logging.INFO, "", 0, "hello world", (), None)
        fmt = _JsonFormatter()
        result = fmt.format(record)
        parsed = orjson.loads(result)
        assert parsed["msg"] == "hello world"
        assert parsed["level"] == "INFO"

    def test_format_includes_context_fields(self) -> None:
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        record.turn_id = "turn-123"
        record.session_id = "sess-456"
        fmt = _JsonFormatter()
        result = fmt.format(record)
        parsed = orjson.loads(result)
        assert parsed["turn_id"] == "turn-123"
        assert parsed["session_id"] == "sess-456"

    def test_format_includes_exc_info(self) -> None:
        record = logging.LogRecord(
            "test",
            logging.ERROR,
            "",
            0,
            "boom",
            (),
            (ValueError, ValueError("oops"), None),
        )
        fmt = _JsonFormatter()
        result = fmt.format(record)
        parsed = orjson.loads(result)
        assert "exc" in parsed

    def test_format_omits_missing_context_fields(self) -> None:
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        # No turn_id or session_id set
        fmt = _JsonFormatter()
        result = fmt.format(record)
        parsed = orjson.loads(result)
        assert "turn_id" not in parsed
        assert "session_id" not in parsed

    def test_format_includes_func_name(self) -> None:
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        record.funcName = "my_function"
        fmt = _JsonFormatter()
        result = fmt.format(record)
        parsed = orjson.loads(result)
        assert parsed["func"] == "my_function"

    def test_format_level_correct(self) -> None:
        record = logging.LogRecord("test", logging.WARNING, "", 0, "msg", (), None)
        fmt = _JsonFormatter()
        result = fmt.format(record)
        parsed = orjson.loads(result)
        assert parsed["level"] == "WARNING"


class TestLoggerInit:
    def test_logger_with_valid_args(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "test.log")
        logger = Logger("test_module", log_file)
        assert logger._logger.name == "test_module"

    def test_blank_name_raises_value_error(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "test.log")
        with pytest.raises(ValueError):
            Logger("", log_file)

    def test_blank_log_file_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            Logger("test_module", "")

    def test_whitespace_name_raises_value_error(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "test.log")
        with pytest.raises(ValueError):
            Logger("   ", log_file)

    def test_whitespace_log_file_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            Logger("test_module", "   ")


class TestLoggerContext:
    def test_set_context_injects_fields(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "test.log")
        logger = Logger("ctx_test", log_file)
        logger.set_context(turn_id="t1", session_id="s1")
        # The filter should have the fields
        assert logger._filter._cv.get().get("turn_id") == "t1"
        assert logger._filter._cv.get().get("session_id") == "s1"

    def test_clear_context_removes_fields(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "test.log")
        logger = Logger("ctx_test", log_file)
        logger.set_context(turn_id="t1")
        logger.clear_context()
        assert logger._filter._cv.get() == {}

    def test_set_context_with_none_omits_field(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "test.log")
        logger = Logger("ctx_test", log_file)
        logger.set_context(turn_id="t1", session_id=None)
        assert "session_id" not in logger._filter._cv.get()


class TestLoggerDelegation:
    def test_info_delegates_to_underlying_logger(
        self, tmp_path: Path, capsys: Any
    ) -> None:  # type: ignore[name-defined]
        log_file = str(tmp_path / "test.log")
        logger = Logger("delegate_test", log_file)
        logger.info("test message")
        captured = capsys.readouterr()
        assert "test message" in captured.err

    def test_warning_delegates_to_underlying_logger(
        self, tmp_path: Path, capsys: Any
    ) -> None:  # type: ignore[name-defined]
        log_file = str(tmp_path / "test.log")
        logger = Logger("delegate_test", log_file)
        logger.warning("warn message")
        captured = capsys.readouterr()
        assert "warn message" in captured.err

    def test_error_delegates_to_underlying_logger(
        self, tmp_path: Path, capsys: Any
    ) -> None:  # type: ignore[name-defined]
        log_file = str(tmp_path / "test.log")
        logger = Logger("delegate_test", log_file)
        logger.error("error message")
        captured = capsys.readouterr()
        assert "error message" in captured.err

    def test_debug_delegates_to_underlying_logger(
        self, tmp_path: Path, capsys: Any
    ) -> None:  # type: ignore[name-defined]
        log_file = str(tmp_path / "test.log")
        logger = Logger("delegate_test", log_file)
        # DEBUG level is below INFO (logger.setLevel(logging.INFO)), so no output expected
        logger.debug("debug message")
        captured = capsys.readouterr()
        assert "debug message" not in captured.err


class TestLoggerStructured:
    def test_structured_log_produces_json(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "structured.log")
        logger = Logger("struct_test", log_file, structured_log=True)
        logger.info("structured message")
        # Read the log file
        content = Path(log_file).read_text(encoding="utf-8")
        parsed = orjson.loads(content.strip())
        assert parsed["msg"] == "structured message"
        assert parsed["level"] == "INFO"

    def test_structured_log_with_context(self, tmp_path: Path) -> None:
        log_file = str(tmp_path / "struct_ctx.log")
        logger = Logger("struct_ctx", log_file, structured_log=True)
        logger.set_context(turn_id="t123")
        logger.info("with context")
        content = Path(log_file).read_text(encoding="utf-8")
        parsed = orjson.loads(content.strip())
        assert parsed["turn_id"] == "t123"


class TestLoggerHandlerDuplication:
    def test_second_logger_same_name_skips_duplicate_handlers(
        self, tmp_path: Path
    ) -> None:
        log_file = str(tmp_path / "dup_test.log")
        _ = Logger("dup_logger", log_file)
        second = Logger("dup_logger", log_file)
        # Should not add duplicate handlers
        handler_count = len(second._logger.handlers)
        assert handler_count <= 2  # FileHandler + StreamHandler (max 2)


class TestLoggerFileFallback:
    def test_file_failure_emits_warning(self, tmp_path: Path) -> None:
        """When file logging fails, a WARNING is emitted via the fallback logger."""
        from unittest.mock import patch

        log_file = str(tmp_path / "nonexistent_dir" / "test.log")

        with patch.object(_fallback_logger, "warning") as mock_warn:
            Logger("fallback_test", log_file)
            mock_warn.assert_called_once()
            msg = mock_warn.call_args[0][0]
            assert "Cannot open log file" in msg


class TestAttachRedactionFilter:
    """REQ-006/REQ-010: unit test for the attach_redaction_filter helper."""

    @patch.object(logging.Logger, "addFilter")
    def test_attach_redaction_filter_adds_filter(
        self, mock_add_filter: MagicMock
    ) -> None:
        """The helper attaches _RedactionFilter to the given logger."""
        from shared.logger import attach_redaction_filter

        logger = logging.getLogger("test.attach_redaction")
        attach_redaction_filter(logger)
        mock_add_filter.assert_called_once()
        assert isinstance(mock_add_filter.call_args[0][0], _RedactionFilter)

    def test_attached_filter_redacts_registered_secret(self) -> None:
        """A log record through the filtered logger redacts a registered secret."""
        import io

        from shared.logger import attach_redaction_filter, register_secret

        logger = logging.getLogger("test.redact")
        handler = logging.StreamHandler(io.StringIO())
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

        # Register a secret and attach the filter
        register_secret("super-secret-value-should-not-leak")
        attach_redaction_filter(logger)

        # Emit a log message containing the secret
        logger.info("Token: super-secret-value-should-not-leak")

        # Verify the secret is redacted in the output
        output = handler.stream.getvalue()
        assert "super-secret-value-should-not-leak" not in output
        assert "***REDACTED***" in output


class TestLogDirOverride:
    """LLMAGENT_LOG_DIR redirects /opt/llm/logs/ paths; unset leaves paths alone.

    Requests use a non-existent /opt/llm/logs/sub/ directory, so a missing override
    makes the file handler fail to open instead of creating a production file.
    """

    @staticmethod
    def _file_handler(logger: Logger) -> logging.FileHandler:
        return next(
            h for h in logger._logger.handlers if isinstance(h, logging.FileHandler)
        )

    def test_log_dir_override_redirects_production_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import uuid

        monkeypatch.setenv("LLMAGENT_LOG_DIR", str(tmp_path / "logs"))
        logger = Logger(f"override-{uuid.uuid4().hex}", "/opt/llm/logs/sub/x.log")
        handler = self._file_handler(logger)
        assert Path(handler.baseFilename) == tmp_path / "logs" / "sub" / "x.log"
        assert (tmp_path / "logs" / "sub").is_dir()
        logger._logger.removeHandler(handler)
        handler.close()

    def test_log_dir_override_leaves_other_paths_unchanged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import uuid

        monkeypatch.setenv("LLMAGENT_LOG_DIR", str(tmp_path / "logs"))
        other = tmp_path / "other.log"
        logger = Logger(f"other-{uuid.uuid4().hex}", str(other))
        handler = self._file_handler(logger)
        assert Path(handler.baseFilename) == other
        logger._logger.removeHandler(handler)
        handler.close()

    def test_apply_log_dir_override_is_inactive_without_variable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from shared.logger import _apply_log_dir_override

        monkeypatch.delenv("LLMAGENT_LOG_DIR", raising=False)
        assert _apply_log_dir_override("/opt/llm/logs/x.log") == "/opt/llm/logs/x.log"


class TestExceptionRedaction:
    """Exception text passes through _redact in both structured and plain mode."""

    def test_registered_secret_in_exception_text_is_redacted_structured(
        self, tmp_path
    ) -> None:

        from shared.logger import Logger, register_secret

        secret = "tok_exception_structured_secret"
        register_secret(secret)
        log_file = str(tmp_path / "exc_structured.log")
        lg = Logger("test.exc_structured", log_file, structured_log=True)
        try:
            raise RuntimeError(f"failed with {secret}")
        except RuntimeError:
            lg.exception("caught error")
        content = Path(log_file).read_text()
        assert secret not in content
        assert "***REDACTED***" in content

    def test_registered_secret_in_exception_text_is_redacted_plain(
        self, tmp_path
    ) -> None:
        from shared.logger import Logger, register_secret

        secret = "tok_exception_plain_secret"
        register_secret(secret)
        log_file = str(tmp_path / "exc_plain.log")
        lg = Logger("test.exc_plain", log_file, structured_log=False)
        try:
            raise RuntimeError(f"failed with {secret}")
        except RuntimeError:
            lg.exception("caught error")
        content = Path(log_file).read_text()
        assert secret not in content
        assert "***REDACTED***" in content

    def test_unregistered_value_in_exception_text_is_preserved(self, tmp_path) -> None:
        from shared.logger import Logger

        log_file = str(tmp_path / "exc_unregistered.log")
        lg = Logger("test.exc_unreg", log_file, structured_log=True)
        try:
            raise RuntimeError("failed with public_value_12345")
        except RuntimeError:
            lg.exception("caught error")
        content = Path(log_file).read_text()
        assert "public_value_12345" in content

    def test_require_str_does_not_echo_value(self) -> None:
        from shared.logger import _require_str

        with pytest.raises(ValueError, match="must be a non-empty str") as exc_info:
            _require_str(12345, "param_name")
        assert "12345" not in str(exc_info.value)


class TestAgentLogPath:
    def test_agent_log_path_is_production_agent_log(self) -> None:
        assert AGENT_LOG_PATH == "/opt/llm/logs/agent.log"
        assert AGENT_LOG_PATH.startswith(_PRODUCTION_LOG_PREFIX)


class TestServerLogPath:
    def test_server_log_path_builds_the_production_literal(self) -> None:
        assert server_log_path("shell-mcp") == "/opt/llm/logs/shell-mcp.log"
        assert server_log_path("shell-mcp").startswith(_PRODUCTION_LOG_PREFIX)

    def test_helper_built_path_redirects_through_logger(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import uuid

        monkeypatch.setenv("LLMAGENT_LOG_DIR", str(tmp_path / "logs"))
        logger = Logger(f"helper-{uuid.uuid4().hex}", server_log_path("helper-mcp"))
        handler = next(
            h for h in logger._logger.handlers if isinstance(h, logging.FileHandler)
        )
        try:
            assert Path(handler.baseFilename) == tmp_path / "logs" / "helper-mcp.log"
        finally:
            logger._logger.removeHandler(handler)
            handler.close()


@pytest.fixture
def debug_logger() -> Iterator[str]:
    name = "debug_handlers_probe"
    yield name
    disable_debug_handlers(name)


class TestDebugHandlers:
    def test_enable_writes_child_debug_records_redacted(
        self, tmp_path: Path, debug_logger: str
    ) -> None:
        register_secret("s3cr3t-debug-value")
        log_file = tmp_path / "debug.log"
        enable_debug_handlers(debug_logger, str(log_file))

        logging.getLogger(f"{debug_logger}.child").debug("v=s3cr3t-debug-value")

        text = log_file.read_text()
        assert "v=***REDACTED***" in text

    def test_enable_twice_attaches_once(
        self, tmp_path: Path, debug_logger: str
    ) -> None:
        enable_debug_handlers(debug_logger, str(tmp_path / "debug.log"))
        enable_debug_handlers(debug_logger, str(tmp_path / "debug.log"))

        assert len(logging.getLogger(debug_logger).handlers) == 2

    def test_disable_removes_handlers_and_restores_level(
        self, tmp_path: Path, debug_logger: str
    ) -> None:
        logging.getLogger(debug_logger).setLevel(logging.ERROR)
        root_handlers = list(logging.getLogger().handlers)
        enable_debug_handlers(debug_logger, str(tmp_path / "debug.log"))

        disable_debug_handlers(debug_logger)
        disable_debug_handlers(debug_logger)

        assert logging.getLogger(debug_logger).handlers == []
        assert logging.getLogger(debug_logger).level == logging.ERROR
        assert logging.getLogger().handlers == root_handlers

    def test_warnings_reach_stderr(
        self,
        tmp_path: Path,
        debug_logger: str,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        enable_debug_handlers(debug_logger, str(tmp_path / "debug.log"))

        logging.getLogger(f"{debug_logger}.child").warning("warn-probe")
        logging.getLogger(f"{debug_logger}.child").debug("debug-probe")

        err = capsys.readouterr().err
        assert "warn-probe" in err
        assert "debug-probe" not in err

    def test_unopenable_log_file_keeps_the_stderr_handler(
        self, tmp_path: Path, debug_logger: str
    ) -> None:
        enable_debug_handlers(debug_logger, str(tmp_path / "missing" / "debug.log"))

        assert len(logging.getLogger(debug_logger).handlers) == 1
