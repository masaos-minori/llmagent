"""Tests for scripts/shared/tool_catalog.py."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from shared.tool_catalog import TOOL_CATALOG_FILENAME, load_tool_catalog


@pytest.fixture()
def catalog_dir(tmp_path: Path) -> Path:
    """Write a minimal tool catalog into tmp_path and return its parent directory."""
    content = '[server.test_server]\nrequired_capability = "test_cap"\n'
    (tmp_path / TOOL_CATALOG_FILENAME).write_text(content, encoding="utf-8")
    return tmp_path


class TestLoadToolCatalog:
    def test_load_tool_catalog_returns_parsed_entries(self, catalog_dir: Path) -> None:
        result = load_tool_catalog(config_dir=catalog_dir)
        assert "server" in result
        assert "test_server" in result["server"]
        assert result["server"]["test_server"]["required_capability"] == "test_cap"

    def test_filename_constant_is_the_read_path(self, tmp_path: Path) -> None:
        wrong_name = tmp_path / "wrong_name.toml"
        wrong_name.write_text(
            '[server.x]\nrequired_capability = "x"\n', encoding="utf-8"
        )
        with pytest.raises((FileNotFoundError, OSError)):
            load_tool_catalog(config_dir=tmp_path)

    def test_invalid_toml_raises_toml_decode_error(self, tmp_path: Path) -> None:
        bad_file = tmp_path / TOOL_CATALOG_FILENAME
        bad_file.write_text("not valid [[[\ntoml", encoding="utf-8")
        with pytest.raises(tomllib.TOMLDecodeError):
            load_tool_catalog(config_dir=tmp_path)
