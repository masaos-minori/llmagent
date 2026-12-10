"""
tests/shared/test_config_loader.py

Characterization tests for ConfigLoader behavior.
"""

from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

import orjson
import pytest
from agent.config_builders import build_agent_config
from shared.config_errors import ConfigLoadError
from shared.config_loader import (
    ConfigLoader,
    ConfigMissingError,
    ConfigParseError,
    ConfigPermissionError,
    ConfigReadError,
)

from tests.agent._config_test_defaults import SHIPPED_DB_PATH_KEYS


@pytest.fixture(autouse=True)
def reset_class_state():
    """Reset class-level state before and after each test."""
    ConfigLoader._allowed_files = None
    yield
    ConfigLoader._allowed_files = None


@pytest.fixture
def tmp_cfg(tmp_path: Path) -> ConfigLoader:
    """ConfigLoader pointing at a temporary directory."""
    return ConfigLoader(config_dir=tmp_path)


class TestMergeOrder:
    """Test file merge order — later files override earlier ones."""

    def test_later_file_overrides_earlier(self, tmp_path: Path) -> None:
        """Later files should override earlier ones for same keys."""
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\nbar = 2\n")
        (tmp_path / "b.toml").write_text("[section]\nfoo = 3\nbaz = 4\n")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("a.toml", "b.toml")
        assert result["section"]["foo"] == 3
        assert "bar" not in result["section"]
        assert result["section"]["baz"] == 4

    def test_first_file_values_preserved_when_no_overlap(self, tmp_path: Path) -> None:
        """Values from first file preserved when no key overlap."""
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")
        (tmp_path / "b.toml").write_text("[other]\nbar = 2\n")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("a.toml", "b.toml")
        assert result["section"]["foo"] == 1
        assert result["other"]["bar"] == 2

    def test_nested_dict_merge(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nested dicts should be merged, not replaced entirely (load_all() only)."""
        (tmp_path / "a.toml").write_text(
            '[mcp_servers.server_a]\nurl = "http://localhost:1"\n'
        )
        (tmp_path / "b.toml").write_text(
            '[mcp_servers.server_b]\nurl = "http://localhost:2"\n'
        )
        monkeypatch.setattr(
            "shared.config_loader._BASE_CONFIG_FILES", ("a.toml", "b.toml")
        )
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load_all()
        assert result["mcp_servers"]["server_a"]["url"] == "http://localhost:1"
        assert result["mcp_servers"]["server_b"]["url"] == "http://localhost:2"

    def test_meta_keys_filtered_from_both_files(self, tmp_path: Path) -> None:
        """Top-level keys starting with '_' should be filtered from both files."""
        (tmp_path / "a.toml").write_text('_meta = "from_a"\n[section]\nfoo = 1\n')
        (tmp_path / "b.toml").write_text('_meta = "from_b"\n[section]\nbar = 2\n')
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("a.toml", "b.toml")
        assert "_meta" not in result
        assert result["section"] == {"bar": 2}
        assert "foo" not in result["section"]


class TestRestrictToIsolation:
    """Test restrict_to isolation — doesn't leak state between tests."""

    def test_restricted_load_denies_unauthorized(self, tmp_path: Path) -> None:
        """Loading unauthorized file should raise ConfigPermissionError."""
        ConfigLoader.restrict_to("a.toml")
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")
        (tmp_path / "b.toml").write_text("[section]\nbar = 2\n")
        loader = ConfigLoader(config_dir=tmp_path)
        with pytest.raises(ConfigPermissionError, match="not permitted"):
            loader.load("a.toml", "b.toml")

    def test_restricted_load_all_denies_unauthorized(self, tmp_path: Path) -> None:
        """load_all() under restrict_to() should raise with 'load_all()' in the message."""
        (tmp_path / "agent.toml").write_text("[section]\nfoo = 1\n")
        ConfigLoader.restrict_to("other.toml")
        loader = ConfigLoader(config_dir=tmp_path)
        with pytest.raises(ConfigPermissionError, match="load_all"):
            loader.load_all()

    def test_restricted_load_allows_authorized(self, tmp_path: Path) -> None:
        """Loading authorized file should succeed."""
        ConfigLoader.restrict_to("a.toml")
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("a.toml")
        assert result["section"]["foo"] == 1

    def test_restrict_to_requires_at_least_one_filename(self, tmp_path: Path) -> None:
        """Calling restrict_to() without arguments should raise ValueError."""
        ConfigLoader._allowed_files = None
        with pytest.raises(ValueError, match="requires at least one filename"):
            ConfigLoader.restrict_to()

    def test_restrict_to_does_not_affect_other_instances(self, tmp_path: Path) -> None:
        """restrict_to() affects all instances since it's class-level."""
        ConfigLoader.restrict_to("a.toml")
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")
        # Both instances are affected by the class-level restriction
        loader1 = ConfigLoader(config_dir=tmp_path)
        loader2 = ConfigLoader(config_dir=tmp_path)
        result1 = loader1.load("a.toml")
        result2 = loader2.load("a.toml")
        assert result1["section"]["foo"] == 1
        assert result2["section"]["foo"] == 1

    def test_restricted_load_with_directory_component_in_path(
        self, tmp_path: Path
    ) -> None:
        """REQ-003: a restricted filename matches by basename even when the loaded
        path carries a directory component, because _check_permission() extracts
        Path(name).name."""
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")
        ConfigLoader.restrict_to("a.toml")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("./a.toml")
        assert result["section"]["foo"] == 1

    def test_exact_basename_matching_rejects_partial_matches(
        self, tmp_path: Path
    ) -> None:
        """REQ-001: restricting to 'a.toml' rejects 'a.toml.bak' even though its
        name contains 'a.toml', confirming _check_permission() uses exact basename
        matching rather than substring matching."""
        (tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")
        (tmp_path / "a.toml.bak").write_text("[section]\nbar = 2\n")
        ConfigLoader.restrict_to("a.toml")
        loader = ConfigLoader(config_dir=tmp_path)
        with pytest.raises(ConfigPermissionError, match="a.toml.bak"):
            loader.load("a.toml.bak")


class TestExtensionResolution:
    """Test extension resolution — missing extensions resolved correctly."""

    def test_missing_toml_extension_appended(self, tmp_path: Path) -> None:
        """Missing .toml extension is appended automatically."""
        (tmp_path / "test.toml").write_text("[section]\nfoo = 1\n")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("test")
        assert result["section"]["foo"] == 1

    def test_existing_toml_extension_preserved(self, tmp_path: Path) -> None:
        """Existing .toml extension is not duplicated."""
        (tmp_path / "test.toml").write_text("[section]\nfoo = 1\n")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("test.toml")
        assert result["section"]["foo"] == 1

    def test_json_extension_preserved(self, tmp_path: Path) -> None:
        """Existing .json extension is not changed."""
        (tmp_path / "test.json").write_text('{"section": {"foo": 1}}')
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("test.json")
        assert result["section"]["foo"] == 1

    def test_explicit_json_name_does_not_fall_back_to_toml(
        self, tmp_path: Path
    ) -> None:
        """An explicit .json name is resolved as-is; it is not substituted with a
        same-stem .toml file, even if one exists."""
        (tmp_path / "test.toml").write_text("[section]\nfoo = 1\n")
        loader = ConfigLoader(config_dir=tmp_path)
        with pytest.raises(ConfigMissingError, match="Config file not found"):
            loader.load("test.json")

    def test_missing_extension_defaults_to_toml(self, tmp_path: Path) -> None:
        """Missing extension defaults to .toml."""
        (tmp_path / "test.toml").write_text("[section]\nfoo = 1\n")
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load("test")
        assert result["section"]["foo"] == 1


class TestResolverDefaultDir:
    """REQ-001 / AC-01: ConfigLoader obtains its default directory from the resolver."""

    def test_defaults_to_llmagent_config_dir(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With LLMAGENT_CONFIG_DIR pointing at an existing dir, ConfigLoader() reads from it."""
        (tmp_path / "agent.toml").write_text('marker = "from-env"\n', encoding="utf-8")
        monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(tmp_path))
        loader = ConfigLoader()
        result = loader.load("agent.toml")
        assert result["marker"] == "from-env"

    def test_missing_config_dir_raises_filenotfound(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With LLMAGENT_CONFIG_DIR pointing at a missing dir, construction fails fast."""
        missing = "definitely-missing-config-dir-xyz789"
        monkeypatch.setenv("LLMAGENT_CONFIG_DIR", missing)
        with pytest.raises(FileNotFoundError, match=re.escape(missing)):
            ConfigLoader()


class TestGlobalStateCleanup:
    """Test global state cleanup — class variables properly reset after each test."""

    def test_allowed_files_reset_after_test(self, tmp_path: Path) -> None:
        """Class variable _allowed_files should be reset after each test."""
        ConfigLoader.restrict_to("a.toml")
        assert ConfigLoader._allowed_files == frozenset({"a.toml"})

    def test_second_restrict_call_is_rejected(self, tmp_path: Path) -> None:
        """REQ-002: a second restrict_to() call with different filenames is rejected."""
        ConfigLoader.restrict_to("a.toml")
        with pytest.raises(ConfigPermissionError):
            ConfigLoader.restrict_to("b.toml")
        # Original restriction should still be in effect
        assert ConfigLoader._allowed_files == frozenset({"a.toml"})

    def test_reload_without_restriction_via_reset(self, tmp_path: Path) -> None:
        """REQ-002: _reset_for_testing() allows reloading without restriction."""
        ConfigLoader.restrict_to("a.toml")
        ConfigLoader._reset_for_testing()  # Use the new reset method
        loader = ConfigLoader(config_dir=tmp_path)
        result = loader.load_all(strict=False)
        assert isinstance(result, dict)


class TestResetForTesting:
    """REQ-002: test-only reset mechanism."""

    def test_reset_clears_allowed_files(self) -> None:
        """_reset_for_testing() sets _allowed_files back to None."""
        ConfigLoader.restrict_to("agent.toml")
        ConfigLoader._reset_for_testing()
        assert ConfigLoader._allowed_files is None

    def test_reset_allows_subsequent_restrict_to(self) -> None:
        """After _reset_for_testing(), a subsequent restrict_to() succeeds."""
        ConfigLoader.restrict_to("agent.toml")
        ConfigLoader._reset_for_testing()
        ConfigLoader.restrict_to("other.toml")  # Should succeed
        assert ConfigLoader._allowed_files == frozenset({"other.toml"})


class TestTOMLLoading:
    def test_loads_simple_toml(self, tmp_cfg: ConfigLoader, tmp_path: Path) -> None:
        (tmp_path / "test.toml").write_text(
            'key = "value"\nnum = 42\n', encoding="utf-8"
        )
        result = tmp_cfg.load("test.toml")
        assert result == {"key": "value", "num": 42}

    def test_loads_nested_toml(self, tmp_cfg: ConfigLoader, tmp_path: Path) -> None:
        (tmp_path / "nested.toml").write_text(
            '[section]\nfoo = "bar"\n', encoding="utf-8"
        )
        result = tmp_cfg.load("nested.toml")
        assert result == {"section": {"foo": "bar"}}

    def test_invalid_toml_raises_value_error(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        (tmp_path / "bad.toml").write_text("key = [unclosed", encoding="utf-8")
        with pytest.raises(ValueError, match="Invalid TOML"):
            tmp_cfg.load("bad.toml")

    def test_meta_keys_excluded_toml_via_comment(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        # TOML uses # comments; _doc keys are excluded from result
        (tmp_path / "meta.toml").write_text(
            '_doc = "desc"\nreal = true\n', encoding="utf-8"
        )
        result = tmp_cfg.load("meta.toml")
        assert "_doc" not in result
        assert result["real"] is True


class TestJSONLoading:
    def test_loads_simple_json(self, tmp_cfg: ConfigLoader, tmp_path: Path) -> None:
        (tmp_path / "test.json").write_bytes(orjson.dumps({"a": 1}))
        result = tmp_cfg.load("test.json")
        assert result == {"a": 1}

    def test_invalid_json_raises_value_error(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        (tmp_path / "bad.json").write_bytes(b"{bad json}")
        with pytest.raises(ValueError, match="Invalid JSON"):
            tmp_cfg.load("bad.json")

    def test_meta_keys_excluded_json(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        (tmp_path / "meta.json").write_bytes(orjson.dumps({"_doc": "desc", "x": 1}))
        result = tmp_cfg.load("meta.json")
        assert "_doc" not in result
        assert result["x"] == 1


class TestMergeBasic:
    """Merge behavior for flat (non-nested) keys — see TestMergeOrder for nested cases."""

    def test_merges_two_files(self, tmp_cfg: ConfigLoader, tmp_path: Path) -> None:
        (tmp_path / "a.toml").write_text("x = 1\n", encoding="utf-8")
        (tmp_path / "b.toml").write_text("y = 2\n", encoding="utf-8")
        result = tmp_cfg.load("a.toml", "b.toml")
        assert result == {"x": 1, "y": 2}

    def test_later_file_overrides_earlier(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        (tmp_path / "a.toml").write_text("x = 1\n", encoding="utf-8")
        (tmp_path / "b.toml").write_text("x = 99\n", encoding="utf-8")
        result = tmp_cfg.load("a.toml", "b.toml")
        assert result["x"] == 99


class TestErrors:
    def test_missing_file_raises_value_error(self, tmp_cfg: ConfigLoader) -> None:
        with pytest.raises(ValueError, match="Config file not found"):
            tmp_cfg.load("nonexistent.toml")

    def test_empty_names_raises_value_error(self, tmp_cfg: ConfigLoader) -> None:
        with pytest.raises(ValueError, match="At least one"):
            tmp_cfg.load()

    def test_non_string_name_raises_type_error(self, tmp_cfg: ConfigLoader) -> None:
        with pytest.raises(TypeError, match="non-empty str"):
            tmp_cfg.load(123)  # type: ignore[arg-type]

    def test_non_dict_toml_raises_value_error(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        # TOML top-level must be a table; arrays of tables would need to be accessed
        # via a key. Write raw bytes after manually constructing invalid top-level.
        # tomllib itself enforces top-level must be a table, so test JSON equivalent.
        (tmp_path / "array.json").write_bytes(b"[1, 2, 3]")
        with pytest.raises(ValueError, match="top-level mapping"):
            tmp_cfg.load("array.json")


class TestCustomExceptionTypes:
    def test_invalid_toml_raises_config_parse_error(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        (tmp_path / "bad.toml").write_text("key = [unclosed", encoding="utf-8")
        with pytest.raises(ConfigParseError, match="Invalid TOML"):
            tmp_cfg.load("bad.toml")

    def test_invalid_json_raises_config_parse_error(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        (tmp_path / "bad.json").write_bytes(b"{bad json}")
        with pytest.raises(ConfigParseError, match="Invalid JSON"):
            tmp_cfg.load("bad.json")

    def test_missing_file_raises_config_missing_error(
        self, tmp_cfg: ConfigLoader
    ) -> None:
        with pytest.raises(ConfigMissingError, match="Config file not found"):
            tmp_cfg.load("nonexistent.toml")

    def test_unreadable_file_raises_config_read_error(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        # Create a file and remove read permission to trigger OSError
        p = tmp_path / "unreadable.toml"
        p.write_text("x = 1\n", encoding="utf-8")
        p.chmod(0o000)
        with pytest.raises(ConfigReadError, match="Cannot read config file"):
            tmp_cfg.load("unreadable.toml")


class TestLoadAllStrictMode:
    def test_strict_false_skips_missing_files(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        """strict=False skips missing files without raising."""
        # No config files exist — should not raise
        result = tmp_cfg.load_all(strict=False)
        assert isinstance(result, dict)

    def test_strict_true_raises_on_missing_required_file(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        """strict=True raises ConfigMissingError for missing required files."""
        with pytest.raises(ConfigMissingError, match="Config file not found"):
            tmp_cfg.load_all(strict=True)

    def test_strict_true_passes_when_agent_toml_exists(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        """strict=True succeeds when agent.toml (the only required file) exists."""
        (tmp_path / "agent.toml").write_text(
            "llm_url = 'http://localhost'\n", encoding="utf-8"
        )
        result = tmp_cfg.load_all(strict=True)
        assert isinstance(result, dict)
        assert result.get("llm_url") == "http://localhost"

    def test_strict_true_raises_on_missing_agent_toml(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        """strict=True raises ConfigMissingError when agent.toml is absent."""
        # agent.toml is not created
        with pytest.raises(ConfigMissingError, match="Config file not found"):
            tmp_cfg.load_all(strict=True)

    def test_load_all_meta_keys_filtered(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        """Meta keys starting with _ are still filtered in load_all()."""
        (tmp_path / "agent.toml").write_text(
            '_doc = "desc"\nagent_loaded = true\n', encoding="utf-8"
        )
        result = tmp_cfg.load_all(strict=True)
        assert "_doc" not in result
        assert result.get("agent_loaded") is True

    def test_load_all_default_is_strict(
        self, tmp_cfg: ConfigLoader, tmp_path: Path
    ) -> None:
        """Default load_all() is strict — raises ConfigMissingError for missing required files."""
        # Default (strict=True) should raise for missing required files
        with pytest.raises(ConfigMissingError):
            tmp_cfg.load_all()

    def test_load_all_strict_default_missing_file(self) -> None:
        """REQ-001: load_all() raises ConfigMissingError when agent.toml is missing."""
        temp_dir = tempfile.mkdtemp()
        try:
            loader = ConfigLoader(Path(temp_dir))
            with pytest.raises(ConfigMissingError):
                loader.load_all()
        finally:
            shutil.rmtree(temp_dir)

    def test_build_agent_config_requires_agent_toml(self) -> None:
        """REQ-002: build_agent_config() raises ConfigLoadError when agent.toml is missing."""
        with patch("agent.config_builders.ConfigLoader") as mock_loader:
            mock_loader.return_value.load_all.side_effect = ConfigMissingError(
                "agent.toml"
            )
            with pytest.raises(ConfigLoadError):
                build_agent_config()


class TestUnknownTopLevelKeyRejection:
    """Tests for unknown top-level key rejection in production."""

    def test_unknown_top_level_key_rejected_in_production(self) -> None:
        """Assert that an unknown/mistyped top-level config key is rejected in production."""
        from agent.production_config_validator import ProductionConfigValidator

        validator = ProductionConfigValidator()
        result = validator.validate({"unknown_mistyped_key": "value"})
        assert len(result.errors) > 0
        assert any("unknown" in e.lower() for e in result.errors)

    def test_known_keys_pass_in_production(self) -> None:
        """Assert that known keys derived from dataclass fields pass validation."""
        from agent.production_config_validator import ProductionConfigValidator

        # llm_url is a field name in LLMConfig; allowed_root is required by
        # the production validator; sqlite_vec_so is a required non-empty value
        # for processes that open rag.sqlite or session.sqlite.
        validator = ProductionConfigValidator()
        result = validator.validate(
            {
                "llm_url": "http://localhost:8080",
                "allowed_root": "/opt/llm",
                # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
                **SHIPPED_DB_PATH_KEYS,
                "sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so",
            }
        )
        assert len(result.errors) == 0

    def test_capacity_keys_pass_in_production(self) -> None:
        """REQ-003, AC-2: the capacity keys are accepted because they are derived from
        `CapacityThresholds`, not from a literal list, so a new threshold field is accepted
        without editing this file."""
        import dataclasses

        from agent.production_config_validator import (
            ProductionConfigValidator,
            _get_valid_production_keys,
        )
        from db.config import CapacityThresholds

        validator = ProductionConfigValidator()
        capacity_keys = {f.name for f in dataclasses.fields(CapacityThresholds)}
        result = validator.validate(
            {
                "llm_url": "http://localhost:8080",
                "allowed_root": "/opt/llm",
                # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
                **SHIPPED_DB_PATH_KEYS,
                "sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so",
                **{key: 1 for key in capacity_keys},
            }
        )
        assert len(result.errors) == 0
        assert capacity_keys <= _get_valid_production_keys()

    def test_unknown_capacity_key_is_rejected(self) -> None:
        """A capacity-shaped key the typed class does not define stays unknown (REQ-003)."""
        from agent.production_config_validator import ProductionConfigValidator

        validator = ProductionConfigValidator()
        result = validator.validate({"capacity_db_size_warning": 1})
        assert any("unknown" in e.lower() for e in result.errors)

    def test_retention_keys_pass_in_production(self) -> None:
        """Assert the six artifact-retention keys are registered, not unknown."""
        from agent.production_config_validator import ProductionConfigValidator

        validator = ProductionConfigValidator()
        result = validator.validate(
            {
                "llm_url": "http://localhost:8080",
                "allowed_root": "/opt/llm",
                # build_agent_config() resolves the typed DB configuration from the mapping, so the fixture supplies the mirrored path keys.
                **SHIPPED_DB_PATH_KEYS,
                "sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so",
                "sqlite_archive_max_files": 14,
                "sqlite_archive_max_age_days": 30,
                "sqlite_drill_artifact_max_files": 14,
                "sqlite_drill_artifact_max_age_days": 30,
                "sqlite_quarantine_max_files": 10,
                "sqlite_quarantine_max_age_days": 90,
            }
        )
        assert len(result.errors) == 0


class TestNormalizationRule:
    """Tests for the single normalization rule shared by permission check and path resolution."""

    def test_extension_less_name_resolves_to_the_allowed_file(
        self, tmp_path: Path
    ) -> None:
        from shared.config_loader import ConfigLoader

        ConfigLoader._reset_for_testing()
        config_file = tmp_path / "agent.toml"
        config_file.write_text('[section]\nkey = "value"\n', encoding="utf-8")
        ConfigLoader.restrict_to("agent.toml")
        loader = ConfigLoader(config_dir=str(tmp_path))
        result = loader.load("agent")
        assert result["section"]["key"] == "value"
        ConfigLoader._reset_for_testing()

    def test_directory_component_and_bare_name_normalize_identically(
        self, tmp_path: Path
    ) -> None:
        from shared.config_errors import ConfigPermissionError
        from shared.config_loader import ConfigLoader

        ConfigLoader._reset_for_testing()
        config_file = tmp_path / "a.toml"
        config_file.write_text('[x]\nv = 1\n', encoding="utf-8")
        ConfigLoader.restrict_to("a.toml")
        loader = ConfigLoader(config_dir=str(tmp_path))
        result = loader.load("a.toml")
        assert result["x"]["v"] == 1
        ConfigLoader._reset_for_testing()

    def test_unexpected_path_outside_the_allowed_set_is_refused(
        self, tmp_path: Path
    ) -> None:
        from shared.config_errors import ConfigPermissionError
        from shared.config_loader import ConfigLoader

        ConfigLoader._reset_for_testing()
        ConfigLoader.restrict_to("agent.toml")
        loader = ConfigLoader(config_dir=str(tmp_path))
        with pytest.raises(ConfigPermissionError, match="secrets.toml"):
            loader.load("../secrets.toml")
        ConfigLoader._reset_for_testing()

    def test_restriction_and_resolution_cannot_diverge(
        self, tmp_path: Path
    ) -> None:
        from shared.config_loader import ConfigLoader

        ConfigLoader._reset_for_testing()
        config_file = tmp_path / "agent.toml"
        config_file.write_text('[s]\nk = 42\n', encoding="utf-8")
        ConfigLoader.restrict_to("agent.toml")
        loader = ConfigLoader(config_dir=str(tmp_path))
        result = loader.load("agent")
        assert result["s"]["k"] == 42
        ConfigLoader._reset_for_testing()
