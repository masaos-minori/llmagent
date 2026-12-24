"""ADR-002: the db/ entry points restrict ConfigLoader to agent.toml."""

from __future__ import annotations

import runpy
from collections.abc import Generator
from pathlib import Path

import pytest
from shared.config_loader import ConfigLoader

_DB_DIR = Path(__file__).resolve().parents[2] / "scripts" / "db"


class _Stop(Exception):
    """Raised instead of loading the configuration."""


@pytest.fixture(autouse=True)
def _unrestricted() -> Generator[None]:
    previous = ConfigLoader._allowed_files
    ConfigLoader._reset_for_testing()
    yield
    ConfigLoader._allowed_files = previous


@pytest.mark.parametrize("module", ["create_schema", "recovery_drill"])
def test_entry_point_restricts_config_loader(
    module: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[frozenset[str] | None] = []

    def _load(self: ConfigLoader, *names: str) -> None:
        seen.append(ConfigLoader._allowed_files)
        raise _Stop

    monkeypatch.setattr(ConfigLoader, "load", _load)

    with pytest.raises(_Stop):
        runpy.run_path(str(_DB_DIR / f"{module}.py"), run_name="__main__")

    assert seen == [frozenset({"agent.toml"})]
