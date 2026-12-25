"""
tests/audit_store/test_writer_config.py
Unit tests for audit_store/writer_config.py and the shipped config/audit_writer.toml.

Covers: the shipped values, every refusal (unknown key, bad limit, bad uid, missing
file), the six recovery and read keys and their defaults, path resolution order, and the
effective allow-list (REQ-002, REQ-009, AC-2, AC-3).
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
        assert config.retention_days == 365
        assert config.batch_rows == 1000
        assert config.startup_verify_events == 100
        assert config.maintenance_allowed_uids == ()
        assert config.sampling_interval_seconds == 10.0
        assert config.free_disk_warning_mb == 4096
        assert config.free_disk_critical_mb == 1024
        assert config.store_size_warning_mb == 1024
        assert config.store_size_critical_mb == 4096
        assert config.wal_size_warning_mb == 64
        assert config.wal_size_critical_mb == 256

    def test_shipped_file_has_no_socket_key(self) -> None:
        keys = tomllib.loads(SHIPPED.read_text(encoding="utf-8"))
        assert not [key for key in keys if "socket" in key]
        assert "socket_path" not in mod.WriterConfig.__dataclass_fields__


class TestValidation:
    def test_defaults_apply_to_an_empty_file(self, tmp_path: Path) -> None:
        assert mod.load_writer_config(_write(tmp_path, "")) == mod.WriterConfig()
        defaults = mod.load_writer_config(_write(tmp_path, ""))
        assert defaults.retention_days == mod.DEFAULT_RETENTION_DAYS
        assert defaults.batch_rows == mod.DEFAULT_BATCH_ROWS
        assert defaults.startup_verify_events == mod.DEFAULT_STARTUP_VERIFY_EVENTS
        # No constant exists for the maintenance list default, so the dataclass field is the rule.
        assert defaults.maintenance_allowed_uids == ()
        assert (
            defaults.sampling_interval_seconds == mod.DEFAULT_SAMPLING_INTERVAL_SECONDS
        )
        assert defaults.free_disk_warning_mb == mod.DEFAULT_FREE_DISK_WARNING_MB
        assert defaults.free_disk_critical_mb == mod.DEFAULT_FREE_DISK_CRITICAL_MB
        assert defaults.store_size_warning_mb == mod.DEFAULT_STORE_SIZE_WARNING_MB
        assert defaults.store_size_critical_mb == mod.DEFAULT_STORE_SIZE_CRITICAL_MB
        assert defaults.wal_size_warning_mb == mod.DEFAULT_WAL_SIZE_WARNING_MB
        assert defaults.wal_size_critical_mb == mod.DEFAULT_WAL_SIZE_CRITICAL_MB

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
            "retention_days = 0",
            "retention_days = -5",
            "batch_rows = 1.5",
            'startup_verify_events = "100"',
            "maintenance_allowed_uids = 1000",
            "maintenance_allowed_uids = [-1]",
            "this is not toml",
            "sampling_interval_seconds = 0",
            "free_disk_warning_mb = 0",
            "free_disk_warning_mb = 1.5",
            'free_disk_critical_mb = "1024"',
            "free_disk_critical_mb = true",
            "store_size_warning_mb = 1.5",
            'store_size_critical_mb = "4096"',
            "wal_size_warning_mb = 0",
            "wal_size_critical_mb = true",
            "store_size_warning_mb = 4096\nstore_size_critical_mb = 1024",
            "wal_size_warning_mb = 256\nwal_size_critical_mb = 64",
            "free_disk_warning_mb = 1024\nfree_disk_critical_mb = 4096",
        ],
    )
    def test_invalid_values_are_refused(self, tmp_path: Path, text: str) -> None:
        with pytest.raises(mod.WriterConfigError):
            mod.load_writer_config(_write(tmp_path, text))

    @pytest.mark.parametrize(
        ("text", "pair"),
        [
            (
                "store_size_warning_mb = 4096\nstore_size_critical_mb = 1024",
                "store_size",
            ),
            ("wal_size_warning_mb = 256\nwal_size_critical_mb = 64", "wal_size"),
            (
                "free_disk_warning_mb = 1024\nfree_disk_critical_mb = 4096",
                "free_disk",
            ),
        ],
    )
    def test_swapped_pair_is_refused_and_names_the_pair(
        self, tmp_path: Path, text: str, pair: str
    ) -> None:
        # The refusal names the pair, not one value, because the contradiction is between them.
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, text))
        assert f"{pair} pair" in str(info.value)

    @pytest.mark.parametrize(
        ("text", "pair"),
        [
            (
                "store_size_warning_mb = 4096\nstore_size_critical_mb = 4096",
                "store_size",
            ),
            ("wal_size_warning_mb = 256\nwal_size_critical_mb = 256", "wal_size"),
            ("free_disk_warning_mb = 2048\nfree_disk_critical_mb = 2048", "free_disk"),
        ],
    )
    def test_equal_pair_is_refused_and_names_the_pair(
        self, tmp_path: Path, text: str, pair: str
    ) -> None:
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, text))
        assert f"{pair} pair" in str(info.value)

    @pytest.mark.parametrize(
        "removed", ["free_disk_warning_percent", "free_disk_critical_percent"]
    )
    def test_a_removed_key_is_refused_as_unknown(
        self, tmp_path: Path, removed: str
    ) -> None:
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, f"{removed} = 12345"))
        message = str(info.value)
        assert "unknown configuration keys" in message
        assert removed in message
        assert "12345" not in message

    def test_missing_file_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(mod.WriterConfigError):
            mod.load_writer_config(tmp_path / "absent.toml")

    def test_error_message_names_the_key_not_the_value(self, tmp_path: Path) -> None:
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, "queue_bound = -12345"))
        assert "queue_bound" in str(info.value)
        assert "12345" not in str(info.value)

    def test_error_message_names_a_new_key_not_the_value(self, tmp_path: Path) -> None:
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, "retention_days = -12345"))
        assert "retention_days" in str(info.value)
        assert "12345" not in str(info.value)


class TestRecoveryAndReadKeys:
    """REQ-009: the recovery and read limits are configuration keys, not module constants."""

    NEW_KEYS = (
        "backup_dir",
        "backup_generations",
        "export_dir",
        "query_row_cap",
        "query_max_period_days",
        "maintenance_frame_bytes",
    )

    def test_the_six_names_are_inside_the_closed_key_set(self) -> None:
        # The unknown-key refusal is computed from `_KEYS`, so a name outside it cannot load.
        for key in self.NEW_KEYS:
            assert key in mod._KEYS
            assert key in mod.WriterConfig.__dataclass_fields__

    def test_the_six_defaults_are_the_approved_values(self, tmp_path: Path) -> None:
        config = mod.load_writer_config(_write(tmp_path, ""))
        assert config.backup_dir == mod.DEFAULT_BACKUP_DIR
        assert config.backup_generations == mod.DEFAULT_BACKUP_GENERATIONS
        assert config.export_dir == mod.DEFAULT_EXPORT_DIR
        assert config.query_row_cap == mod.DEFAULT_QUERY_ROW_CAP
        assert config.query_max_period_days == mod.DEFAULT_QUERY_MAX_PERIOD_DAYS
        assert config.maintenance_frame_bytes == mod.DEFAULT_MAINTENANCE_FRAME_BYTES

    def test_the_shipped_file_carries_the_six_approved_values(self) -> None:
        config = mod.load_writer_config(SHIPPED)
        assert config.backup_dir == "/opt/llm/backups/audit"
        assert config.backup_generations == 10
        assert config.export_dir == "/opt/llm/run/audit_exports"
        assert config.query_row_cap == 1000
        assert config.query_max_period_days == 90
        # The value the owner amended on 2026-12-08 during procedure 3: the full-cap query
        # reply measures 651056 B, which the first recorded value cannot carry.
        assert config.maintenance_frame_bytes == 1048576

    @pytest.mark.parametrize(
        ("key", "text"),
        [
            ("backup_dir", 'backup_dir = ""'),
            ("backup_dir", "backup_dir = 3"),
            ("backup_generations", "backup_generations = 0"),
            ("backup_generations", 'backup_generations = "10"'),
            ("export_dir", 'export_dir = ""'),
            ("export_dir", "export_dir = 3"),
            ("query_row_cap", "query_row_cap = -1"),
            ("query_row_cap", "query_row_cap = true"),
            ("query_max_period_days", "query_max_period_days = 0"),
            ("query_max_period_days", "query_max_period_days = 1.5"),
            ("maintenance_frame_bytes", "maintenance_frame_bytes = 0"),
            ("maintenance_frame_bytes", "maintenance_frame_bytes = true"),
        ],
    )
    def test_a_bad_value_is_refused_and_names_the_key(
        self, tmp_path: Path, key: str, text: str
    ) -> None:
        with pytest.raises(mod.WriterConfigError) as info:
            mod.load_writer_config(_write(tmp_path, text))
        assert key in str(info.value)

    def test_the_maintenance_limit_does_not_widen_the_runtime_limit(
        self, tmp_path: Path
    ) -> None:
        # AC-3: the two frame limits are independent, so a maintenance reply size cannot
        # change what the append path accepts.
        config = mod.load_writer_config(
            _write(tmp_path, "maintenance_frame_bytes = 1048576")
        )
        assert config.maintenance_frame_bytes == 1048576
        assert config.max_frame_bytes == mod.DEFAULT_MAX_FRAME_BYTES == 16384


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

    def test_maintenance_list_uses_the_same_rule(self) -> None:
        # The two allow-lists are separate lists resolved by the same rule (REQ-002, AC-2).
        assert mod.effective_uids(mod.WriterConfig().maintenance_allowed_uids) == {
            os.geteuid()
        }
        assert mod.effective_uids((1002,)) == {1002}

    def test_the_two_lists_stay_separate_when_only_one_is_configured(
        self, tmp_path: Path
    ) -> None:
        # The maintenance list is its own list, not a copy of the runtime one (REQ-002, AC-2).
        config = mod.load_writer_config(
            _write(tmp_path, "allowed_uids = [1]\nmaintenance_allowed_uids = []")
        )
        assert config.allowed_uids == (1,)
        assert config.maintenance_allowed_uids == ()


# The order in which the loader validates keys: the first bad value names the error.
_VALIDATION_ORDER = (
    "store_path",
    "sampling_interval_seconds",
    "free_disk_warning_mb",
    "free_disk_critical_mb",
    "store_size_warning_mb",
    "store_size_critical_mb",
    "wal_size_warning_mb",
    "wal_size_critical_mb",
    "backup_dir",
    "export_dir",
    "max_frame_bytes",
    "queue_bound",
    "request_timeout_seconds",
    "allowed_uids",
    "retention_days",
    "batch_rows",
    "startup_verify_events",
    "maintenance_allowed_uids",
    "backup_generations",
    "query_row_cap",
    "query_max_period_days",
    "maintenance_frame_bytes",
)


class TestAcceptedKeys:
    def test_accepted_keys_equal_the_config_fields(self) -> None:
        names = set(mod.WriterConfig.__dataclass_fields__)
        assert mod._KEYS == names
        assert set(_VALIDATION_ORDER) == names

    def test_every_accepted_key_is_loaded(self, tmp_path: Path) -> None:
        values: dict[str, object] = {
            "store_path": "/x/audit.sqlite",
            "max_frame_bytes": 11,
            "queue_bound": 12,
            "request_timeout_seconds": 13.5,
            "allowed_uids": [14],
            "retention_days": 15,
            "batch_rows": 16,
            "startup_verify_events": 17,
            "maintenance_allowed_uids": [18],
            "sampling_interval_seconds": 19.5,
            "free_disk_warning_mb": 21,
            "free_disk_critical_mb": 20,
            "store_size_warning_mb": 22,
            "store_size_critical_mb": 23,
            "wal_size_warning_mb": 24,
            "wal_size_critical_mb": 25,
            "backup_dir": "/x/backups",
            "backup_generations": 26,
            "export_dir": "/x/exports",
            "query_row_cap": 27,
            "query_max_period_days": 28,
            "maintenance_frame_bytes": 29,
        }
        text = "\n".join(f"{key} = {value!r}" for key, value in values.items())
        config = mod.load_writer_config(_write(tmp_path, text))
        for key, value in values.items():
            expected = tuple(value) if isinstance(value, list) else value
            assert getattr(config, key) == expected

    @pytest.mark.parametrize("index", range(len(_VALIDATION_ORDER)))
    def test_first_bad_value_names_the_error(self, tmp_path: Path, index: int) -> None:
        text = "\n".join(f"{key} = -1" for key in _VALIDATION_ORDER[index:])
        with pytest.raises(
            mod.WriterConfigError, match=f"^{_VALIDATION_ORDER[index]} "
        ):
            mod.load_writer_config(_write(tmp_path, text))

    def test_pair_check_precedes_the_directories(self, tmp_path: Path) -> None:
        text = "wal_size_warning_mb = 9\nwal_size_critical_mb = 9\nbackup_dir = -1"
        with pytest.raises(mod.WriterConfigError, match="^wal_size pair"):
            mod.load_writer_config(_write(tmp_path, text))
