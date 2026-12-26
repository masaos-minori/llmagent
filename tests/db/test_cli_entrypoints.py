"""tests/db/test_cli_entrypoints.py
Unit tests for the cli_main entry points that the llmctl binary calls
(db.create_schema and db.recovery_drill). They load config/agent.toml at the process
boundary and pass typed objects down; the heavy work is stubbed here.
"""

from pathlib import Path

import db.create_schema as cs
import db.recovery_drill as rd
import pytest
from shared.config_loader import ConfigLoader


@pytest.fixture
def agent_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    (cfg_dir / "agent.toml").write_text(
        "\n".join(
            [
                'sqlite_vec_so = "/unused/vec0.so"',
                f'rag_db_path = "{tmp_path / "rag.sqlite"}"',
                f'session_db_path = "{tmp_path / "session.sqlite"}"',
                f'workflow_db_path = "{tmp_path / "workflow.sqlite"}"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(cfg_dir))
    # restrict_to is process-wide state; do not leak it into other tests.
    monkeypatch.setattr(ConfigLoader, "restrict_to", classmethod(lambda _c, *_a: None))
    return cfg_dir


def test_create_schema_cli_main_returns_zero_on_success(
    agent_config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[object] = []
    monkeypatch.setattr(cs, "create_schema", seen.append)
    assert cs.cli_main() == 0
    assert len(seen) == 1


def test_create_schema_cli_main_returns_one_on_failure(
    agent_config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(_cfg: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(cs, "create_schema", boom)
    assert cs.cli_main() == 1


@pytest.mark.parametrize(
    ("passed", "code"), [(True, rd.EXIT_OK), (False, rd.EXIT_DRILL_FAILED)]
)
def test_recovery_drill_cli_main_maps_the_drill_result(
    agent_config: Path,
    monkeypatch: pytest.MonkeyPatch,
    passed: bool,
    code: int,
) -> None:
    monkeypatch.setattr(rd, "run_drill", lambda **_kw: passed)
    assert rd.cli_main(["--domain", "all"]) == code
