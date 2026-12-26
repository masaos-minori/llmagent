"""tests/shared/test_toml_get.py
Unit tests for the shared.toml_get CLI used by deploy/setup_services.sh.
"""

from pathlib import Path

import pytest
from shared import toml_get

pytestmark = pytest.mark.characterization


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "agent.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_read_value_strips_trailing_slashes_on_request(tmp_path: Path) -> None:
    path = _write(tmp_path, 'llm_url = "http://host:8080//"\n')
    assert toml_get.read_value(path, "llm_url", rstrip_slash=True) == "http://host:8080"
    assert (
        toml_get.read_value(path, "llm_url", rstrip_slash=False) == "http://host:8080//"
    )


@pytest.mark.parametrize("text", ['other = "x"\n', "llm_url = 5\n", "not = [valid\n"])
def test_read_value_is_empty_for_missing_wrongly_typed_or_broken_input(
    tmp_path: Path, text: str
) -> None:
    assert (
        toml_get.read_value(_write(tmp_path, text), "llm_url", rstrip_slash=True) == ""
    )


def test_read_value_is_empty_for_an_unreadable_file(tmp_path: Path) -> None:
    assert toml_get.read_value(tmp_path / "absent.toml", "k", rstrip_slash=False) == ""


def test_main_prints_the_value_and_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path, 'llm_url = "http://h/"\n')
    assert toml_get.main([str(path), "llm_url", "--rstrip-slash"]) == 0
    assert capsys.readouterr().out == "http://h\n"
