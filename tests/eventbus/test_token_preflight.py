"""tests/eventbus/test_token_preflight.py
Unit tests for the Event Bus token-map preflight used by deploy/load_env.sh.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from eventbus import auth, token_preflight
from eventbus.config import EventBusConfig

from tests.eventbus.eventbus_helpers import eventbus_test_config


@pytest.fixture(autouse=True)
def _restore_generation() -> Iterator[None]:
    before = auth.current_generation()
    yield
    if before is not None:
        auth.publish_generation(before)


def test_consistent_config_has_no_problem(tmp_path: Path) -> None:
    config: EventBusConfig = eventbus_test_config(tmp_path)
    assert token_preflight.find_problem(config) is None


def test_a_token_missing_from_the_map_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config: EventBusConfig = eventbus_test_config(tmp_path)
    monkeypatch.setattr(auth, "build_and_publish_generation", lambda _c: None)
    monkeypatch.setattr(
        auth,
        "current_generation",
        lambda: type("G", (), {"principals": {}})(),
    )
    problem = token_preflight.find_problem(config)
    assert problem is not None
    assert "absent from the token map" in problem


def test_a_fingerprint_mismatch_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config: EventBusConfig = eventbus_test_config(tmp_path)
    auth.build_and_publish_generation(config)
    # Keep the published map and change only how the fingerprint is re-derived.
    monkeypatch.setattr(auth, "build_and_publish_generation", lambda _c: None)
    monkeypatch.setattr(auth, "_derive_token_fingerprint", lambda _t: "wrong")
    problem = token_preflight.find_problem(config)
    assert problem is not None
    assert "fingerprint mismatch" in problem


def test_main_reports_the_problem_and_returns_one(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    config: EventBusConfig = eventbus_test_config(tmp_path)
    monkeypatch.setattr(token_preflight, "load_config", lambda _p: config)
    monkeypatch.setattr(token_preflight, "find_problem", lambda _c: "boom")
    assert token_preflight.main() == 1
    assert capsys.readouterr().err == "boom\n"


def test_main_returns_zero_for_a_consistent_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config: EventBusConfig = eventbus_test_config(tmp_path)
    monkeypatch.setattr(token_preflight, "load_config", lambda _p: config)
    assert token_preflight.main() == 0
