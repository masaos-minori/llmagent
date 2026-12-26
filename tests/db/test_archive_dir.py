"""tests/db/test_archive_dir.py
Unit test for the db.archive_dir CLI used by deploy/init_db.sh.
"""

from pathlib import Path

import pytest
from db import archive_dir


def test_main_prints_the_resolved_archive_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    (cfg_dir / "agent.toml").write_text(
        f'db_archive_dir = "{tmp_path / "archive"}"\n', encoding="utf-8"
    )
    monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(cfg_dir))
    expected = archive_dir.resolve_archive_dir(
        archive_dir.DbMaintenanceConfig.from_mapping(
            archive_dir.ConfigLoader().load("agent.toml")
        )
    )
    assert archive_dir.main() == 0
    assert capsys.readouterr().out == f"{expected}\n"
