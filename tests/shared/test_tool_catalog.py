"""Tests for scripts/shared/tool_catalog.py."""

from __future__ import annotations

import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest
from shared.tool_catalog import (
    TOOL_CATALOG_FILENAME,
    load_tool_catalog,
    required_capability_or_none,
)


def _recording_warn() -> tuple[Callable[..., None], list[str]]:
    """Return a warn callable that records each rendered message."""
    rendered: list[str] = []

    def warn(fmt: str, *args: object) -> None:
        rendered.append(fmt % args)

    return warn, rendered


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


class TestRequiredCapabilityOrNone:
    """REQ-001 / REQ-004 / REQ-005: the single fail-open handler of the catalog read."""

    def test_catalog_entry_returns_the_declared_capability(
        self, catalog_dir: Path
    ) -> None:
        warn, rendered = _recording_warn()
        assert (
            required_capability_or_none(
                "test_server", warn=warn, context="Shared", config_dir=catalog_dir
            )
            == "test_cap"
        )
        assert rendered == []

    def test_server_without_an_entry_returns_none_without_warning(
        self, catalog_dir: Path
    ) -> None:
        warn, rendered = _recording_warn()
        assert (
            required_capability_or_none(
                "absent", warn=warn, context="Shared", config_dir=catalog_dir
            )
            is None
        )
        assert rendered == []

    def test_missing_catalog_warns_once_and_returns_none(self, tmp_path: Path) -> None:
        """The exact legacy text is the record the caller's warn callable receives."""
        server_key = "srv"
        with pytest.raises(OSError) as exc_info:
            load_tool_catalog(config_dir=tmp_path)
        expected = (
            f"Shared: tool catalog unavailable for {server_key!r}: {exc_info.value}"
        )
        warn, rendered = _recording_warn()
        assert (
            required_capability_or_none(
                server_key, warn=warn, context="Shared", config_dir=tmp_path
            )
            is None
        )
        assert rendered == [expected]

    def test_invalid_toml_warns_once_and_returns_none(self, tmp_path: Path) -> None:
        bad_file = tmp_path / TOOL_CATALOG_FILENAME
        bad_file.write_text("not valid [[[\ntoml", encoding="utf-8")
        warn, rendered = _recording_warn()
        assert (
            required_capability_or_none(
                "srv", warn=warn, context="Shared", config_dir=tmp_path
            )
            is None
        )
        assert len(rendered) == 1
        assert rendered[0].startswith("Shared: tool catalog unavailable for 'srv': ")


def test_shipped_catalog_every_server_declares_required_capability() -> None:
    """The legacy `ready` fallback (D-6) stays, but no shipped server relies on it."""
    path = Path(__file__).resolve().parents[2] / "config" / TOOL_CATALOG_FILENAME
    servers = tomllib.loads(path.read_text(encoding="utf-8")).get("server", {})

    assert servers, "the shipped catalog declares no [server.*] entry"
    missing = [
        key
        for key, entry in servers.items()
        if not isinstance(entry.get("required_capability"), str)
        or not entry["required_capability"]
    ]
    assert not missing, f"servers without a required_capability: {missing}"
