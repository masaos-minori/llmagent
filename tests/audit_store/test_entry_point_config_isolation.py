"""ADR-002: the audit_store entry points restrict ConfigLoader to their own file."""

from __future__ import annotations

import argparse
import runpy
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from shared.config_loader import ConfigLoader

_AUDIT_DIR = Path(__file__).resolve().parents[2] / "scripts" / "audit_store"


class _Stop(Exception):
    """Raised instead of running the command."""


@pytest.fixture(autouse=True)
def _unrestricted() -> Generator[None]:
    previous = ConfigLoader._allowed_files
    ConfigLoader._reset_for_testing()
    yield
    ConfigLoader._allowed_files = previous


@pytest.mark.parametrize("module", ["writer_main", "maintenance_cli"])
def test_entry_point_restricts_config_loader(
    module: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[frozenset[str] | None] = []

    def _parse(*_args: Any, **_kwargs: Any) -> None:
        seen.append(ConfigLoader._allowed_files)
        raise _Stop

    monkeypatch.setattr(argparse.ArgumentParser, "parse_known_args", _parse)

    with pytest.raises(_Stop):
        runpy.run_path(str(_AUDIT_DIR / f"{module}.py"), run_name="__main__")

    assert seen == [frozenset({"audit_writer.toml"})]
