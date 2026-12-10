"""tests/tools/test_check_conftest_integrity.py
Tests for tools/check_conftest_integrity.py.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pytest

import tools.check_conftest_integrity as cci

REQUIRED_FIXTURES = ("_reset_tool_registry", "_reset_web_search_health_and_metrics")


def _conftest_text(fixture_names: Iterable[str]) -> str:
    """Build conftest source defining every named fixture with autouse=True."""
    blocks = [
        f"@pytest.fixture(autouse=True)\ndef {name}():\n    yield"
        for name in fixture_names
    ]
    return "import pytest\n\n\n" + "\n\n\n".join(blocks) + "\n"


_VALID_CONFTEST = _conftest_text(REQUIRED_FIXTURES)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _named_fixture(finding: dict[str, str]) -> str:
    """The fixture name embedded in a finding's detail text."""
    return finding["detail"].split("'")[1]


class TestValidConftest:
    def test_complete_conftest_reports_no_findings(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(conftest_path, _VALID_CONFTEST)
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        assert findings == []


class TestConftestMissing:
    def test_missing_file_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        (tmp_path / "tests").mkdir(parents=True)
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        categories = {f["category"] for f in findings}
        assert "conftest-missing" in categories


class TestSuspiciousBackupFile:
    def test_bak_sibling_is_reported_even_when_conftest_itself_is_fine(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The historical incident: the real file was renamed to `.bak` --
        detect the suspicious sibling regardless of the real file's state.
        """
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(conftest_path, _VALID_CONFTEST)
        _write(tmp_path / "tests" / "conftest.py.bak", "# stale debris\n")
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-suspicious-backup-file"
        assert findings[0]["file"] == "tests/conftest.py.bak"


class TestMissingRequiredFixture:
    def test_missing_fixture_name_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            "import pytest\n\n\n"
            "@pytest.fixture(autouse=True)\n"
            "def _reset_tool_registry():\n"
            "    yield\n",
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-missing-fixture"
        assert "_reset_web_search_health_and_metrics" in findings[0]["detail"]

    def test_fixture_present_but_not_autouse_is_still_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A fixture with the right name but autouse=False (or dropped
        entirely) no longer runs for every test -- same failure mode.
        """
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            "import pytest\n\n\n"
            "@pytest.fixture(autouse=True)\n"
            "def _reset_tool_registry():\n"
            "    yield\n\n\n"
            "@pytest.fixture(autouse=False)\n"
            "def _reset_web_search_health_and_metrics():\n"
            "    yield\n",
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-missing-fixture"


class TestProductionDbGuardRequired:
    def test_manifest_lists_session_guard(self) -> None:
        assert "_guard_production_db_files" in cci.REQUIRED_AUTOUSE_FIXTURES

    def test_removed_session_guard_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(
                name
                for name in cci.REQUIRED_AUTOUSE_FIXTURES
                if name != "_guard_production_db_files"
            ),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(
            conftest_path, cci.REQUIRED_AUTOUSE_FIXTURES
        )

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-missing-fixture"
        assert "_guard_production_db_files" in findings[0]["detail"]

    def test_guard_present_but_not_autouse_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(
                name
                for name in cci.REQUIRED_AUTOUSE_FIXTURES
                if name != "_guard_production_db_files"
            )
            + "\n\n@pytest.fixture(autouse=False)\n"
            + "def _guard_production_db_files():\n"
            + "    yield\n",
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(
            conftest_path, cci.REQUIRED_AUTOUSE_FIXTURES
        )

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-missing-fixture"
        assert "_guard_production_db_files" in findings[0]["detail"]

    def test_real_conftest_has_no_findings(self) -> None:
        findings = cci.find_conftest_findings(
            cci.CONFTEST_PATH, cci.REQUIRED_AUTOUSE_FIXTURES
        )

        assert findings == []


class TestFixtureNotRegistered:
    """REQ-002: an autouse fixture the manifest does not name is a hard finding."""

    def test_autouse_fixture_absent_from_manifest_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(REQUIRED_FIXTURES + ("_reset_db_write_gate",)),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, REQUIRED_FIXTURES)

        assert len(findings) == 1
        assert findings[0]["category"] == "conftest-fixture-not-registered"
        assert "_reset_db_write_gate" in findings[0]["detail"]

    def test_registered_autouse_fixture_reports_no_finding(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """AC-002's other half: the same fixture is silent once the manifest names it."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        manifest = REQUIRED_FIXTURES + ("_reset_db_write_gate",)
        _write(conftest_path, _conftest_text(manifest))
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, manifest)

        assert findings == []

    def test_both_manifest_directions_are_reported_in_one_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The two directions are different defects and both must survive one pass."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(("_reset_tool_registry", "_reset_db_write_gate")),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(
            conftest_path, ("_reset_tool_registry", "_gone_from_the_conftest")
        )

        categories = {f["category"] for f in findings}
        assert categories == {
            "conftest-missing-fixture",
            "conftest-fixture-not-registered",
        }
        assert len(findings) == 2

    def test_unregistered_findings_are_ordered_by_fixture_name(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-002 emits from a set, so the order has to be pinned."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path,
            _conftest_text(("_z_unregistered_fixture", "_a_unregistered_fixture")),
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)

        findings = cci.find_conftest_findings(conftest_path, ())

        assert [_named_fixture(f) for f in findings] == [
            "_a_unregistered_fixture",
            "_z_unregistered_fixture",
        ]

    def test_main_exit_code_is_one_for_an_unregistered_fixture(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(
            conftest_path, _conftest_text(REQUIRED_FIXTURES + ("_new_autouse_fixture",))
        )
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)
        monkeypatch.setattr(cci, "CONFTEST_PATH", conftest_path)
        monkeypatch.setattr(cci, "REQUIRED_AUTOUSE_FIXTURES", REQUIRED_FIXTURES)

        assert cci.main([]) == 1

    def test_main_exit_code_is_zero_when_the_manifest_is_complete(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-006: the gated exit code keeps returning 0 for a clean repository."""
        conftest_path = tmp_path / "tests" / "conftest.py"
        _write(conftest_path, _conftest_text(REQUIRED_FIXTURES))
        monkeypatch.setattr(cci, "ROOT_DIR", tmp_path)
        monkeypatch.setattr(cci, "CONFTEST_PATH", conftest_path)
        monkeypatch.setattr(cci, "REQUIRED_AUTOUSE_FIXTURES", REQUIRED_FIXTURES)

        assert cci.main([]) == 0


class TestManifestCompleteness:
    """REQ-001: the manifest covers the real conftest without going through the tool's own rule."""

    def test_manifest_names_every_autouse_fixture_of_the_real_conftest(self) -> None:
        defined = cci.extract_autouse_fixture_names(
            cci.CONFTEST_PATH.read_text(encoding="utf-8")
        )

        assert defined - set(cci.REQUIRED_AUTOUSE_FIXTURES) == set()

    def test_manifest_names_the_two_fixtures_this_plan_registers(self) -> None:
        assert "_reset_db_write_gate" in cci.REQUIRED_AUTOUSE_FIXTURES
        assert "_reset_config_loader_state" in cci.REQUIRED_AUTOUSE_FIXTURES
