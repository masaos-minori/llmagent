"""tests/test_mdq_config.py

Tests covering `MdqConfig` construction/validation, both directly and via
`MdqService.__init__` (config-driven fail-fast on invalid values).

Written in Phase 1 before the production change: the construction and boolean
assertions describe the strict boundary REQ-007 requires and fail against current
source, which supplies field defaults and coerces recognized boolean tokens. Each
assertion names the disagreement it pins. They pass after seq 06 lands.
"""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import mkstemp
from types import MappingProxyType
from typing import Any

import pydantic
import pytest
from mcp_servers.mdq.mdq_models import MdqConfig
from mcp_servers.mdq.mdq_service import MdqService
from mcp_servers.mdq.startup_config import MDQ_CONFIG_FILE, StartupConfig
from shared.config_loader import ConfigLoader
from shared.config_validator import RagConfigValidator

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract


def _explicit(**overrides: object) -> Any:
    """The full explicit payload REQ-007 requires: every key supplied, no defaults.

    The rejection tests build on this so a failure is the field under test rather than
    a missing key.
    """
    payload: dict[str, object] = {
        "allowed_dirs": ["/srv/docs"],
        "include_globs": ["*.md"],
        "exclude_globs": [".git/**", "__pycache__/**"],
        "max_snippet_chars": 500,
        "max_chunk_chars": 10000,
        "max_file_bytes": 100000,
        "search_timeout_sec": 30,
        "max_results_limit": 100,
        "max_chars_per_chunk": 10000,
        "max_total_result_chars": 100000,
        "max_outline_items": 500,
        "max_grep_matches": 200,
        "max_chars_per_match": 500,
        "context_before": 2,
        "context_after": 2,
        "enable_grep": True,
        "max_outline_depth": 6,
        "sqlite_busy_timeout": 5000,
    }
    payload.update(overrides)
    return payload


class TestMdqConfigExplicitValues:
    """REQ-007: construction takes explicit values; no field has an implicit default."""

    def test_explicit_values_construct_successfully(self) -> None:
        cfg = MdqConfig(**_explicit())
        assert cfg.allowed_dirs == ["/srv/docs"]
        assert cfg.include_globs == ["*.md"]
        assert cfg.exclude_globs == [".git/**", "__pycache__/**"]
        assert cfg.max_snippet_chars == 500
        assert cfg.max_chunk_chars == 10000
        assert cfg.max_file_bytes == 100000
        assert cfg.search_timeout_sec == 30
        assert cfg.enable_grep is True
        assert cfg.max_grep_matches == 200
        assert cfg.max_chars_per_match == 500
        assert cfg.context_before == 2
        assert cfg.context_after == 2
        assert cfg.max_results_limit == 100
        assert cfg.max_chars_per_chunk == 10000
        assert cfg.max_total_result_chars == 100000
        assert cfg.max_outline_items == 500
        assert cfg.max_outline_depth == 6
        assert cfg.sqlite_busy_timeout == 5000

    def test_construction_requires_every_key(self) -> None:
        ctor: Any = MdqConfig
        with pytest.raises(pydantic.ValidationError):
            ctor()

        # The values below are the ones the model supplies today; REQ-007 removes them,
        # so a payload that omits one key is refused instead of silently defaulted.
        for field in _explicit():
            payload: Any = dict(_explicit())
            del payload[field]
            with pytest.raises(pydantic.ValidationError) as excinfo:
                MdqConfig(**payload)
            missing = [e for e in excinfo.value.errors() if e["loc"] == (field,)]
            assert missing, f"{field} is still defaulted, so omitting it constructs"


class TestMdqConfigNumericValidation:
    @pytest.mark.parametrize(
        "field",
        [
            "max_snippet_chars",
            "max_chunk_chars",
            "max_file_bytes",
            "search_timeout_sec",
            "max_results_limit",
            "max_chars_per_chunk",
            "max_total_result_chars",
            "max_outline_items",
            "max_grep_matches",
            "max_chars_per_match",
            "max_outline_depth",
            "sqlite_busy_timeout",
        ],
    )
    @pytest.mark.parametrize("bad_value", [0, -1])
    def test_rejects_non_positive(self, field: str, bad_value: int) -> None:
        with pytest.raises(pydantic.ValidationError):
            MdqConfig(**_explicit(**{field: bad_value}))

    @pytest.mark.parametrize("field", ["context_before", "context_after"])
    def test_rejects_negative_but_allows_zero(self, field: str) -> None:
        with pytest.raises(pydantic.ValidationError):
            MdqConfig(**_explicit(**{field: -1}))
        cfg = MdqConfig(**_explicit(**{field: 0}))
        assert getattr(cfg, field) == 0


class TestMdqConfigListValidation:
    @pytest.mark.parametrize(
        "field", ["allowed_dirs", "include_globs", "exclude_globs"]
    )
    def test_rejects_non_list(self, field: str) -> None:
        with pytest.raises(pydantic.ValidationError):
            MdqConfig(**_explicit(**{field: "not-a-list"}))


class TestMdqConfigBoolValidation:
    """REQ-007: a declared bool accepts only a bool; nothing is coerced."""

    def test_rejects_non_bool_enable_grep(self) -> None:
        with pytest.raises(pydantic.ValidationError):
            MdqConfig(**_explicit(enable_grep="not-a-bool"))

    def test_recognized_boolean_tokens_are_rejected_not_coerced(self) -> None:
        for bad_value in ("true", 1):
            with pytest.raises(pydantic.ValidationError) as excinfo:
                MdqConfig(**_explicit(enable_grep=bad_value))
            errors = [e for e in excinfo.value.errors() if e["loc"] == ("enable_grep",)]
            assert errors, f"{bad_value!r} is still coerced instead of rejected"
            # pydantic's error dict names the key `msg`; `message` is the JSON form.
            message = errors[0]["msg"]
            assert "enable_grep" in message
            assert str(bad_value) not in message, (
                "the error text names the field path only, never the configured value (AC-6)"
            )


class TestMdqConfigCapacityFields:
    """REQ-002, REQ-003, AC-2: capacity keys are optional, unit-suffixed, and direction-checked."""

    def test_omitted_capacity_keys_resolve_to_none(self) -> None:
        """Model level: an omitted capacity key carries no level; `None` is the unconfigured state.

        The shipped owner file configures the eight interim pairs (capthr001); this test
        pins the model default, not the shipped file, which has its own shipped-state test.
        """
        cfg = MdqConfig(**_explicit())
        for field in (
            "db_size_warning_mb",
            "db_size_critical_mb",
            "wal_size_warning_mb",
            "wal_size_critical_mb",
            "free_disk_warning_mb",
            "free_disk_critical_mb",
            "growth_rate_warning_mb_per_hour",
            "growth_rate_critical_mb_per_hour",
            "retention_lag_warning_seconds",
            "retention_lag_critical_seconds",
        ):
            assert getattr(cfg, field) is None, f"{field} has a numeric default"

        # Optionality is scoped to the capacity fields: an existing key is still required,
        # so the payload rule of REQ-007 is unchanged by these fields.
        payload: Any = dict(_explicit(db_size_warning_mb=500))
        del payload["max_snippet_chars"]
        with pytest.raises(pydantic.ValidationError):
            MdqConfig(**payload)

        # The parsed value is what the configuration supplies, not a pinned default.
        cfg = MdqConfig(**_explicit(db_size_warning_mb=500, db_size_critical_mb=900))
        assert cfg.db_size_warning_mb == 500
        assert cfg.db_size_critical_mb == 900

    def test_field_names_are_the_canonical_unit_suffixed_keys(self) -> None:
        """The model accepts the same key names the shared capacity rule requires (AC-2).

        `MdqConfig` does not check a suffix by itself; the suffix rule lives in the shared
        validator, so the model field names must be the canonical unit-suffixed keys, and a key
        without the canonical unit fails through the validator rather than through the model.
        """
        validator = RagConfigValidator()
        result = validator.validate(
            {"db_size_warning_bytes": 1, "db_size_critical_bytes": 2}
        )
        errors = [error for error in result.errors if "unit" in error]
        assert errors, (
            "a non-unit-suffixed capacity key is not reported by the shared rule"
        )

        for field in (
            "db_size_warning_mb",
            "wal_size_critical_mb",
            "free_disk_warning_mb",
            "growth_rate_critical_mb_per_hour",
            "retention_lag_warning_seconds",
        ):
            assert field in MdqConfig.model_fields, (
                f"{field} is not a canonical unit-suffixed field"
            )

    def test_high_water_pair_above_critical_is_rejected(self) -> None:
        """A high-water pair with warning above critical contradicts the severity direction."""
        with pytest.raises(pydantic.ValidationError) as excinfo:
            MdqConfig(**_explicit(db_size_warning_mb=900, db_size_critical_mb=500))
        message = str(excinfo.value)
        assert "db_size" in message
        # The wording is the shared definition's, so the model and the DB layer report the same
        # violation the same way (REQ-002).
        assert "severity direction" in message

    def test_free_disk_pair_below_critical_is_rejected(self) -> None:
        """Free disk is a low-water metric: its pair runs the other way from the size metrics."""
        with pytest.raises(pydantic.ValidationError) as excinfo:
            MdqConfig(**_explicit(free_disk_warning_mb=20, free_disk_critical_mb=200))
        assert "free_disk" in str(excinfo.value)

        # The correct low-water direction is accepted.
        cfg = MdqConfig(**_explicit(free_disk_warning_mb=200, free_disk_critical_mb=20))
        assert cfg.free_disk_warning_mb == 200
        assert cfg.free_disk_critical_mb == 20

    def test_an_unconfigured_pair_is_not_direction_checked(self) -> None:
        """One configured side has no pair to compare, so no level and no rejection."""
        cfg = MdqConfig(**_explicit(db_size_critical_mb=900))
        assert cfg.db_size_warning_mb is None
        assert cfg.db_size_critical_mb == 900

    def test_shipped_mdq_config_carries_the_interim_capacity_pairs(
        self, monkeypatch
    ) -> None:
        """capthr001 shipped-state pin: the owner file's eight capacity keys parse as configured."""
        monkeypatch.setenv("MCP_MDQ_AUTH_TOKEN", "shipped-test-token")
        config_dir = Path(__file__).resolve().parents[3] / "config"
        raw = ConfigLoader(config_dir=config_dir).load(MDQ_CONFIG_FILE)
        shipped = {
            field: raw[field]
            for field in (
                "db_size_warning_mb",
                "db_size_critical_mb",
                "wal_size_warning_mb",
                "wal_size_critical_mb",
                "free_disk_warning_mb",
                "free_disk_critical_mb",
                "growth_rate_warning_mb_per_hour",
                "growth_rate_critical_mb_per_hour",
            )
        }
        assert shipped == {
            "db_size_warning_mb": 200,
            "db_size_critical_mb": 500,
            "wal_size_warning_mb": 50,
            "wal_size_critical_mb": 150,
            "free_disk_warning_mb": 20000,
            "free_disk_critical_mb": 5000,
            "growth_rate_warning_mb_per_hour": 100.0,
            "growth_rate_critical_mb_per_hour": 300.0,
        }
        # The shipped payload parses through the model the startup config feeds.
        cfg = MdqConfig(**_explicit(**shipped))
        assert cfg.db_size_warning_mb == 200
        assert cfg.free_disk_critical_mb == 5000
        assert cfg.growth_rate_warning_mb_per_hour == 100.0


class TestMdqServiceConfigValidation:
    """The service consumes the validated result; it reads no configuration and defaults nothing.

    Patching `ConfigLoader` here would assert a read that no longer exists, so the service tests
    supply the result explicitly (the same rule seq 23 records for the model tests).
    """

    def test_valid_explicit_values_construct_service(self, tmp_path: Path) -> None:
        fd, db = mkstemp(suffix=".db", dir=str(tmp_path))
        try:
            svc = MdqService(
                make_startup(db, max_snippet_chars=250, allowed_dirs=[str(tmp_path)])
            )
            assert svc.max_snippet_chars == 250
            assert svc.allowed_dirs == [str(tmp_path)]
        finally:
            os.close(fd)

    def test_invalid_config_value_fails_construction(self, tmp_path: Path) -> None:
        fd, db = mkstemp(suffix=".db", dir=str(tmp_path))
        try:
            with pytest.raises(pydantic.ValidationError):
                MdqService(make_startup(db, max_snippet_chars=-5))
        finally:
            os.close(fd)

    def test_missing_key_fails_construction(self, tmp_path: Path) -> None:
        """A result that omits a declared key is a construction failure, not a default (REQ-007)."""
        fd, db = mkstemp(suffix=".db", dir=str(tmp_path))
        try:
            payload: Any = dict(_explicit())
            del payload["max_snippet_chars"]
            startup = StartupConfig(
                values=MappingProxyType(payload), db_path=db, auth_token="test-token"
            )
            with pytest.raises(pydantic.ValidationError):
                MdqService(startup)
        finally:
            os.close(fd)
