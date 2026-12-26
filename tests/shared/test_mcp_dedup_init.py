"""tests/shared/test_mcp_dedup_init.py
Unit tests for the shared.mcp_dedup_init CLI used by deploy/init_db.sh.
"""

from pathlib import Path

import pytest
from shared import mcp_dedup_init

_REPO_CONFIG = Path(__file__).resolve().parents[2] / "config"

pytestmark = pytest.mark.characterization


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    db_dir = tmp_path / "db"
    db_dir.mkdir()
    for toml in _REPO_CONFIG.glob("*_mcp_server.toml"):
        # The store must live in the contract directory (LLMAGENT_DB_DIR).
        text = toml.read_text(encoding="utf-8").replace(
            "/opt/llm/db/mcp_dedup.sqlite", str(db_dir / "mcp_dedup.sqlite")
        )
        (cfg_dir / toml.name).write_text(text, encoding="utf-8")
    monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(cfg_dir))
    monkeypatch.setenv("LLMAGENT_DB_DIR", str(db_dir))
    return tmp_path


def test_first_run_initializes_and_verifies_the_store(
    sandbox: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mcp_dedup_init.main() == 0
    out = capsys.readouterr().out
    assert "OK: dedup store verified" in out
    assert (sandbox / "db" / "mcp_dedup.sqlite").is_file()
    # A second run opens the now-healthy store and verifies it again.
    assert mcp_dedup_init.main() == 0


def test_missing_dedup_tables_fail_the_gate(
    sandbox: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for toml in (sandbox / "config").glob("*_mcp_server.toml"):
        toml.unlink()
    assert mcp_dedup_init.main() == 1
    assert "no [dedup] table found" in capsys.readouterr().err


def test_invalid_dedup_table_fails_the_gate(
    sandbox: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = next((sandbox / "config").glob("*_mcp_server.toml"))
    text = target.read_text(encoding="utf-8").replace(
        "max_attempts = 3", "max_attempts = 0"
    )
    target.write_text(text, encoding="utf-8")
    assert mcp_dedup_init.main() == 1
    assert "dedup config validation failed" in capsys.readouterr().err


def test_corrupt_store_is_refused_without_touching_it(
    sandbox: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = sandbox / "db" / "mcp_dedup.sqlite"
    store.write_bytes(b"not a sqlite database")
    assert mcp_dedup_init.main() == 1
    assert "[gate]" in capsys.readouterr().err
    assert store.read_bytes() == b"not a sqlite database"
