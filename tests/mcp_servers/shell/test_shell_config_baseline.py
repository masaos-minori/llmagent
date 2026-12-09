"""tests/mcp_servers/shell/test_shell_config_baseline.py — Shell config value contracts.

Asserts that a default is applied only to an absent key, that an explicit invalid value is
refused rather than silently defaulted, and that the declared shell key set rejects an unknown
key (REQ-009, AC-7).
"""

from __future__ import annotations

import pytest
from mcp_servers.shell.shell_models import ShellConfig
from shared.config_field_types import RULE_UNKNOWN_KEY, ConfigFieldTypeError

_SECTION = "shell_mcp_server.toml"


def _config(**overrides: object) -> ShellConfig:
    """Read a config dict through the parser with the given keys, or absent when not given."""
    return ShellConfig.from_dict(dict(overrides))


class TestAbsentKeyDefaults:
    """Only an absent key takes its default."""

    def test_absent_keys_take_the_declared_defaults(self) -> None:
        cfg = _config()
        assert cfg.max_timeout_sec == 300
        assert cfg.max_output_kb == 4096
        assert cfg.max_memory_mb == 512
        assert cfg.kill_grace_sec == 2.0
        assert cfg.kill_policy == "sigterm_then_sigkill"
        assert cfg.shell_path == "/usr/bin:/bin"
        assert cfg.shell_sandbox_backend == "firejail"

    def test_present_value_is_kept(self) -> None:
        cfg = _config(max_timeout_sec=60, shell_path="/bin")
        assert cfg.max_timeout_sec == 60
        assert cfg.shell_path == "/bin"


class TestExplicitInvalidValueRejected:
    """An explicit invalid value is a contract violation, not an unset value."""

    @pytest.mark.parametrize("value", [0, -1, None, "300"])
    def test_numeric_field_rejects_invalid_value(self, value: object) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            _config(max_timeout_sec=value)
        assert excinfo.value.field_path == f"{_SECTION}.max_timeout_sec"

    @pytest.mark.parametrize("value", [0, -1.0, None])
    def test_float_field_rejects_invalid_value(self, value: object) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            _config(kill_grace_sec=value)
        assert excinfo.value.field_path == f"{_SECTION}.kill_grace_sec"

    @pytest.mark.parametrize("key", ["command_allowlist", "shell_path", "kill_policy"])
    def test_field_with_no_empty_contract_rejects_empty_value(self, key: str) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            _config(**{key: () if key == "command_allowlist" else ""})
        assert excinfo.value.field_path == f"{_SECTION}.{key}"

    def test_list_field_rejects_none(self) -> None:
        with pytest.raises(ConfigFieldTypeError):
            _config(command_allowlist=None)


class TestDeclaredKeySet:
    """The declared shell key set rejects an unknown key by name."""

    def test_unknown_key_is_rejected(self) -> None:
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            _config(unknown_key="value")
        assert excinfo.value.rule == RULE_UNKNOWN_KEY.name
        assert excinfo.value.field_path == f"{_SECTION}.unknown_key"

    def test_declared_keys_are_accepted(self) -> None:
        cfg = _config(
            command_allowlist=["ls"],
            shell_cwd_allowed_dirs=["/opt/llm/storage"],
            default_cwd="/opt/llm/storage",
            max_timeout_sec=120,
            max_output_kb=1024,
            max_memory_mb=256,
            kill_policy="sigkill_only",
            kill_grace_sec=1.5,
            execution_user="www-data",
            shell_path="/usr/bin:/bin",
            shell_sandbox_backend="firejail",
            env_allowlist=["LANG"],
            env_denylist=["LD_PRELOAD"],
            auth_token="token",
        )
        assert cfg.command_allowlist == ["ls"]
        assert cfg.kill_policy == "sigkill_only"

    def test_removed_audit_log_path_is_rejected_by_name(self) -> None:
        """The removed key is rejected by name and the message never carries its value."""
        d: dict[str, object] = {
            "command_allowlist": ["ls"],
            "shell_cwd_allowed_dirs": ["/opt/llm/storage"],
            "default_cwd": "/opt/llm/storage",
            "max_timeout_sec": 120,
            "max_output_kb": 1024,
            "max_memory_mb": 256,
            "kill_policy": "sigkill_only",
            "kill_grace_sec": 1.5,
            "execution_user": "www-data",
            "shell_path": "/usr/bin:/bin",
            "shell_sandbox_backend": "firejail",
            "env_allowlist": ["LANG"],
            "env_denylist": ["LD_PRELOAD"],
            "auth_token": "token",
            "audit_log_path": "/should/not/appear/in/the/message",
        }
        with pytest.raises(ConfigFieldTypeError) as excinfo:
            ShellConfig.from_dict(d)
        message = str(excinfo.value)
        assert "audit_log_path" in message
        assert "was removed" in message
        assert excinfo.value.rule == RULE_UNKNOWN_KEY.name
        assert "/should/not/appear" not in message

    def test_keys_whose_contract_allows_emptiness_stay_accepted(self) -> None:
        """No default cwd, no identity switch, and no environment filter are valid states."""
        cfg = _config(
            command_allowlist=["ls"],
            shell_cwd_allowed_dirs=["/opt/llm/storage"],
            shell_path="/usr/bin:/bin",
            default_cwd="",
            execution_user="",
            env_allowlist=[],
            env_denylist=[],
        )
        assert cfg.default_cwd == ""
        assert cfg.execution_user == ""
        assert cfg.env_allowlist == []
