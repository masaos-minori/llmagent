"""
tests/audit_store/test_writer_config.py
Unit tests for audit_store/writer_config.py and the shipped config/audit_writer.toml.

Covers: the shipped values, every refusal (unknown key, bad limit, bad uid, missing
file), path resolution order, and the effective allow-list (REQ-002, AC-2).
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

import pytest
from audit_store import writer_config as mod

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = ROOT / "config" / "audit_writer.toml"


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "audit_writer.toml"
    path.write_text(text, encoding="utf-8")
    return path


class TestShippedFile:
    def test_shipped_file_has_the_approved_values(self) -> None:
        config = mod.load_writer_config(SHIPPED)
        assert config.store_path == "/opt/llm/db/audit.sqlite"
        assert config.max_frame_bytes == 16384
        assert config.queue_bound == 256
        assert config.request_timeout_seconds == 5.0
        assert config.allowed_uids == ()

    def test_shipped_file_has_no_socket_key(self) -> None:
        keys = tomllib.loads(SHIPPED.read_text(encoding="utf-8"))
        assert not [key for key in keys if "socket" in key]
        assert "socket_path" not in mod.WriterConfig.__dataclass_fields__


class TestValidation:
    def test_defaults_apply_to_an_empty_file(self, tmp_path: Path) -> None:
        assert mod.load_writer_config(_write(tmp_path, "")) == mod.WriterConfig()

    @pytest.mark.parametrize(
        "text",
        [
            "surprise = 1",
            "max_frame_bytes = 0",
            "max_frame_bytes = -5",
            'queue_bound = "many"',
            "queue_bound = true",
            "request_timeout_seconds = 0",
            'store_path = ""',
            "store_path = 3",
            "allowed_uids = [-1]",
            "allowed_uids = 1000",
            'allowed_uids = ["root"]',
            "this is not toml",
        ],
    )
    def test_invalid_values_are_refused(self, tmp_path: Path, text: str) -> None:
        with pytest.raises(mod.WriterConfigError):
            mod.load_writer_config(_write(tmp_path, text))

    def test_missing_file_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(mod.WriterConfigError):
            mod.load_writer_config(tmp_path / "absent.toml")

    def test_error_message_names_the_key_not_the_value(self, tmp_path: Path) -> None:
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, "queue_bound = -12345"))
        assert "queue_bound" in str(info.value)
        assert "12345" not in str(info.value)


class TestPathResolution:
    def test_argument_wins_over_environment(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        env_file = _write(tmp_path, "queue_bound = 7")
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(env_file))
        arg_dir = tmp_path / "arg"
        arg_dir.mkdir()
        arg_file = _write(arg_dir, "queue_bound = 9")
        assert mod.load_writer_config(arg_file).queue_bound == 9

    def test_environment_wins_over_default(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(_write(tmp_path, "queue_bound = 7")))
        assert mod.load_writer_config().queue_bound == 7

    def test_default_path_is_used_when_nothing_else_is_given(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv(mod.CONFIG_ENV_VAR, raising=False)
        monkeypatch.setattr(mod, "DEFAULT_CONFIG_PATH", str(SHIPPED))
        assert mod.load_writer_config().max_frame_bytes == 16384


class TestEffectiveAllowList:
    def test_empty_list_means_own_effective_uid(self) -> None:
        assert mod.effective_allowed_uids(mod.WriterConfig()) == {os.geteuid()}

    def test_configured_list_is_used_as_given(self) -> None:
        config = mod.WriterConfig(allowed_uids=(1000, 1001))
        assert mod.effective_allowed_uids(config) == {1000, 1001}
