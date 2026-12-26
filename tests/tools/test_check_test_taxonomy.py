"""tests/tools/test_check_test_taxonomy.py
Tests for tools/check_test_taxonomy.py.

The `repo_scan` rule (the `taudit001` section 6 boundary, enforced by this gate) carries the coverage
for the four checkers that have neither a pre-commit hook nor a validation gate:
`check_canonical_document_prose`, `memory_package_surface_scan`, `no_compatibility_policy_gate`, and
the in-process runner exercised by `tests/tools/test_inprocess_checks.py`; the marked set is what
selects their live-reading tests.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.check_test_taxonomy as ctt

REASON = "issues/done/20261119-145310_cliplc012_characterization-test-split.md"

REGISTERED_PYPROJECT = '[tool.pytest.ini_options]\nmarkers = ["characterization", "contract", "repo_scan"]\n'


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture_root(root: Path) -> Path:
    """A repository fixture with the registered markers and the classified areas."""
    _write(root / "pyproject.toml", REGISTERED_PYPROJECT)
    (root / "tests" / "agent").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "shared").mkdir(parents=True, exist_ok=True)
    return root


def _baseline(root: Path, entries: list[str]) -> Path:
    path = root / "baseline.txt"
    _write(path, "".join(f"{line}\n" for line in entries))
    return path


def _run(root: Path, baseline: Path, *extra: str) -> int:
    return ctt.main(["--root", str(root), "--baseline", str(baseline), *extra])


def _skip_fixture(root: Path, name: str, source: str) -> Path:
    """Write one fixture module carrying a taxonomy marker plus the skip code under test.

    Returns an empty baseline, so the only reported condition is the skip rule.
    """
    _write(root / "tests" / "agent" / name, source)
    return _baseline(root, [])


class TestUnclassifiedModule:
    def test_module_in_a_classified_area_without_a_marker_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py", "def test_a():\n    assert True\n"
        )

        assert _run(root, _baseline(root, [])) == 1
        assert "unclassified-module: tests/agent/test_x.py" in capsys.readouterr().out

    def test_module_outside_the_classified_areas_is_not_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "tools" / "test_y.py", "def test_a():\n    assert True\n"
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_baseline_entry_exempts_a_module_in_a_classified_area(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py", "def test_a():\n    assert True\n"
        )

        assert _run(root, _baseline(root, [f"tests/agent/test_x.py\t{REASON}"])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_a_baseline_module_that_now_has_a_marker_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            "import pytest\n\npytestmark = pytest.mark.contract\n\n"
            "def test_a():\n    assert True\n",
        )
        baseline = _baseline(root, [f"tests/agent/test_x.py\t{REASON}"])

        assert _run(root, baseline) == 1
        assert (
            "baseline-entry-classified: tests/agent/test_x.py"
            in capsys.readouterr().out
        )


class TestRequirementCitation:
    def test_contract_module_without_a_citation_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            "import pytest\n\npytestmark = pytest.mark.contract\n\n"
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        assert (
            "contract-without-citation: tests/agent/test_x.py"
            in capsys.readouterr().out
        )

    def test_a_requirement_number_counts_as_a_citation(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""Verifies REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_an_archived_issue_path_counts_as_a_citation(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            f'"""Source: {REASON}."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_a_registry_path_counts_as_a_citation(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "config" / "documentation_canonical_sources.toml",
            'version = "1"\n\n[[canonical_sources]]\n'
            'decision_target = "x.y"\nclaim_type = "runtime-behavior"\n'
            'source_paths = ["scripts/agent/stdin_reader.py"]\narea = "Agent"\n',
        )
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""Verifies scripts/agent/stdin_reader.py."""\n'
            "import pytest\n\npytestmark = pytest.mark.contract\n\n"
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_characterization_module_needs_no_citation(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            "import pytest\n\npytestmark = pytest.mark.characterization\n\n"
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out


class TestBothKinds:
    def test_module_level_both_kinds_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            "import pytest\n\npytestmark = [pytest.mark.characterization, pytest.mark.contract]\n\n"
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        out = capsys.readouterr().out
        assert "module-level-both-kinds: tests/agent/test_x.py" in out

    def test_a_mixed_module_is_allowed_through_per_test_markers(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.characterization\n\n'
            "@pytest.mark.contract\n"
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_a_test_claiming_both_kinds_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.characterization\n\n'
            "@pytest.mark.contract\n@pytest.mark.characterization\n"
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        assert (
            "test-claims-both-kinds: tests/agent/test_x.py" in capsys.readouterr().out
        )


class TestRegisteredMarkers:
    def test_marker_not_registered_in_pyproject_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "pyproject.toml",
            '[tool.pytest.ini_options]\nmarkers = ["contract"]\n',
        )
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.characterization\n\n'
            "def test_a():\n    assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        assert "marker-not-registered: tests/agent/test_x.py" in capsys.readouterr().out


class TestReadOnly:
    def test_a_module_that_raises_at_import_time_is_still_scanned(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\nraise RuntimeError\n',
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out


class TestBaselineInputErrors:
    def test_a_line_without_an_issue_path_is_rejected(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        baseline = _baseline(root, ["tests/agent/test_x.py\tlegacy behavior"])

        assert _run(root, baseline) == 2
        assert "must name an issue path" in capsys.readouterr().err

    def test_a_line_without_a_tab_is_rejected(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        baseline = _baseline(root, [f"tests/agent/test_x.py {REASON}"])

        assert _run(root, baseline) == 2
        assert "expected" in capsys.readouterr().err


class TestReportMode:
    def _junit(self, root: Path, cases: list[tuple[str, str, bool]]) -> Path:
        lines = [f'<testsuites><testsuite name="pytest" tests="{len(cases)}">']
        for classname, name, failed in cases:
            case = f'<testcase classname="{classname}" name="{name}">'
            if failed:
                case += '<failure message="boom">trace</failure>'
            lines.append(case + "</testcase>")
        lines.append("</testsuite></testsuites>")
        path = root / "report.xml"
        _write(path, "".join(lines))
        return path

    def test_report_groups_counts_by_module(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "def test_a():\n    assert True\n",
        )
        report = self._junit(root, [("tests.agent.test_x", "test_a", False)])

        assert _run(root, _baseline(root, []), "--junit-xml", str(report)) == 0
        out = capsys.readouterr().out
        assert "contract: 1 tests, 0 failure(s)" in out

    def test_characterization_failure_is_report_only(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            "import pytest\n\npytestmark = pytest.mark.characterization\n\n"
            "def test_a():\n    assert True\n",
        )
        report = self._junit(root, [("tests.agent.test_x", "test_a", True)])

        assert _run(root, _baseline(root, []), "--junit-xml", str(report)) == 0
        out = capsys.readouterr().out
        assert "characterization: 1 tests, 1 failure(s)" in out
        assert "tests/agent/test_x.py: 1 failure(s)" in out

    def test_contract_failure_exits_non_zero(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "def test_a():\n    assert True\n",
        )
        report = self._junit(root, [("tests.agent.test_x", "test_a", True)])

        assert _run(root, _baseline(root, []), "--junit-xml", str(report)) == 1
        assert "contract: 1 tests, 1 failure(s)" in capsys.readouterr().out

    def test_failure_in_a_baseline_module_exits_non_zero(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py", "def test_a():\n    assert True\n"
        )
        baseline = _baseline(root, [f"tests/agent/test_x.py\t{REASON}"])
        report = self._junit(root, [("tests.agent.test_x", "test_a", True)])

        assert _run(root, baseline, "--junit-xml", str(report)) == 1
        assert "unclassified: 1 tests, 1 failure(s)" in capsys.readouterr().out

    def test_a_parametrized_id_falls_back_to_the_module_kind(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "def test_a():\n    assert True\n",
        )
        report = self._junit(root, [("tests.agent.test_x", "test_a[case-1]", False)])

        assert _run(root, _baseline(root, []), "--junit-xml", str(report)) == 0
        assert "contract: 1 tests, 0 failure(s)" in capsys.readouterr().out

    def test_an_empty_run_is_an_input_error(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        report = self._junit(root, [])

        assert _run(root, _baseline(root, []), "--junit-xml", str(report)) == 2
        assert "no testcase found" in capsys.readouterr().err


class TestUnconditionalSkipRule:
    def _skip_lines(self, text: str) -> list[str]:
        """The reported unconditional-skip lines, so two runs can be compared."""
        return [
            line for line in text.splitlines() if "unconditional skip marker" in line
        ]

    def test_unconditional_skip_on_test_function_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        source = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "@pytest.mark.skip\n"
            "def test_a():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_skip_function.py", source)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        line = source.splitlines().index("@pytest.mark.skip") + 1
        assert "Unconditional-skip" in out
        assert "tests/agent/test_skip_function.py" in out
        assert f"(mark.skip at line {line})" in out

    def test_unconditional_skip_on_class_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        source = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "@pytest.mark.skip\n"
            "class TestX:\n    def test_a(self):\n        assert True\n"
        )
        baseline = _skip_fixture(root, "test_skip_class.py", source)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        line = source.splitlines().index("@pytest.mark.skip") + 1
        assert "Unconditional-skip" in out
        assert "tests/agent/test_skip_class.py" in out
        assert f"(mark.skip at line {line})" in out

    def test_unconditional_skipif_true_on_class_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        on_class = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            '@pytest.mark.skipif(True, reason="dead pin")\n'
            "class TestX:\n    def test_a(self):\n        assert True\n"
        )
        on_function = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            '@pytest.mark.skipif(1 == 1, reason="dead pin")\n'
            "def test_a():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_skipif_class.py", on_class)
        _skip_fixture(root, "test_skipif_function.py", on_function)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        class_line = (
            on_class.splitlines().index('@pytest.mark.skipif(True, reason="dead pin")')
            + 1
        )
        function_line = (
            on_function.splitlines().index(
                '@pytest.mark.skipif(1 == 1, reason="dead pin")'
            )
            + 1
        )
        assert "Unconditional-skip" in out
        assert "tests/agent/test_skipif_class.py" in out
        assert f"(mark.skipif(True) at line {class_line})" in out
        assert "tests/agent/test_skipif_function.py" in out
        assert f"(mark.skipif(True) at line {function_line})" in out

    def test_unconditional_skip_in_module_pytestmark_is_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        list_form = (
            '"""REQ-003."""\nimport pytest\n\n'
            "pytestmark = [pytest.mark.contract, pytest.mark.skip]\n\n"
            "def test_a():\n    assert True\n"
        )
        single_value = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.skip\n\n'
            "@pytest.mark.contract\n"
            "def test_a():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_skipmark_list.py", list_form)
        _skip_fixture(root, "test_skipmark_single_value.py", single_value)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        list_line = (
            list_form.splitlines().index(
                "pytestmark = [pytest.mark.contract, pytest.mark.skip]"
            )
            + 1
        )
        single_line = (
            single_value.splitlines().index("pytestmark = pytest.mark.skip") + 1
        )
        assert "Unconditional-skip" in out
        assert "no findings" in out
        assert "tests/agent/test_skipmark_list.py" in out
        assert f"(mark.skip at line {list_line})" in out
        assert "tests/agent/test_skipmark_single_value.py" in out
        assert f"(mark.skip at line {single_line})" in out

    def test_conditional_skipif_is_not_reported(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        comparison_form = (
            '"""REQ-003."""\nimport pathlib\nimport pytest\n\n'
            "pytestmark = [pytest.mark.contract, pytest.mark.skipif("
            'not pathlib.Path("/absent/vec0.so").exists(), reason="gate")]\n\n'
            "def test_a():\n    assert True\n"
        )
        computed_constant = (
            '"""REQ-003."""\nimport os\nimport pytest\n\n'
            'pytestmark = pytest.mark.contract\n_FLAG = os.environ.get("X") is None\n\n'
            '@pytest.mark.skipif(_FLAG, reason="computed gate")\n'
            "def test_a():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_gate_comparison.py", comparison_form)
        _skip_fixture(root, "test_gate_computed.py", computed_constant)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        assert "no findings" in out
        assert "Unconditional-skip" not in out

    def test_module_without_skip_marker_reports_nothing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        source = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "def test_a():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_clean.py", source)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        assert "no findings" in out
        assert "Unconditional-skip" not in out

    def test_unconditional_skip_never_enters_findings(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        source = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "@pytest.mark.skip\n"
            "class TestX:\n    def test_a(self):\n        assert True\n\n"
            '@pytest.mark.skipif(True, reason="dead pin")\n'
            "def test_b():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_several_markers.py", source)

        assert _run(root, baseline) == 0
        out = capsys.readouterr().out
        assert "no findings" in out
        assert len(self._skip_lines(out)) == 2

    def test_unconditional_skip_keeps_exit_code_zero(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        source = (
            '"""REQ-003."""\nimport pytest\n\npytestmark = pytest.mark.contract\n\n'
            "@pytest.mark.skip\n"
            "def test_a():\n    assert True\n"
        )
        baseline = _skip_fixture(root, "test_exit_code.py", source)

        assert _run(root, baseline) == 0
        plain_out = capsys.readouterr().out
        assert "no findings" in plain_out

        report = root / "report.xml"
        _write(
            report,
            '<testsuites><testsuite name="pytest" tests="1">'
            '<testcase classname="tests.agent.test_exit_code" name="test_a">'
            "</testcase></testsuite></testsuites>",
        )

        assert _run(root, baseline, "--junit-xml", str(report)) == 0
        junit_out = capsys.readouterr().out
        assert self._skip_lines(plain_out) == self._skip_lines(junit_out)


class TestRepoScanRule:
    """Fixture cases for the `repo_scan` rule (the section 6 boundary, both directions)."""

    def test_repo_scan_unmarked_live_def_finding(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pathlib\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "_ROOT = pathlib.Path(__file__).resolve().parents[2]\n\n"
            "def test_a():\n"
            "    names = sorted(p.name for p in _ROOT.rglob('*.toml'))\n"
            "    assert names\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        assert (
            "repo_scan-unmarked-live-def: tests/agent/test_x.py"
            in capsys.readouterr().out
        )

    def test_repo_scan_unmarked_live_def_pass_when_fixture_built(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "def test_a(tmp_path):\n"
            "    names = sorted(p.name for p in tmp_path.rglob('*.toml'))\n"
            "    assert names == []\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        assert "no findings" in capsys.readouterr().out

    def test_repo_scan_unmarked_live_def_through_same_module_helper(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pathlib\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "_ROOT = pathlib.Path(__file__).resolve().parents[2]\n\n"
            "def _shipped_names():\n"
            "    return sorted(p.name for p in _ROOT.glob('*.toml'))\n\n"
            "def test_a():\n    assert 'pyproject.toml' in _shipped_names()\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        assert (
            "repo_scan-unmarked-live-def: tests/agent/test_x.py"
            in capsys.readouterr().out
        )

    def test_repo_scan_orphan_decorator_finding(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "@pytest.mark.repo_scan\n"
            "def _helper():\n    return 1\n\n"
            "def test_a():\n    assert _helper() == 1\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        out = capsys.readouterr().out
        assert "repo_scan-orphan-decorator: tests/agent/test_x.py" in out

    def test_repo_scan_decorator_on_test_def_passes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pathlib\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "_ROOT = pathlib.Path(__file__).resolve().parents[2]\n\n"
            "@pytest.mark.repo_scan\n"
            "def test_a():\n"
            "    names = sorted(p.name for p in _ROOT.glob('*.toml'))\n"
            "    assert names\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        out = capsys.readouterr().out
        assert "no findings" in out
        assert (
            "repo_scan markers (report-only, never blocking): "
            "1 decorator line(s) across 1 gated module(s), 1 collected test def(s)"
            in out
        )

    def test_repo_scan_decorator_on_test_class_passes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pathlib\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "_ROOT = pathlib.Path(__file__).resolve().parents[2]\n\n"
            "@pytest.mark.repo_scan\n"
            "class TestLive:\n"
            "    def test_a(self):\n"
            "        names = sorted(p.name for p in _ROOT.glob('*.toml'))\n"
            "        assert names\n",
        )

        assert _run(root, _baseline(root, [])) == 0
        out = capsys.readouterr().out
        assert "no findings" in out
        assert (
            "repo_scan markers (report-only, never blocking): "
            "1 decorator line(s) across 1 gated module(s), 1 collected test def(s)"
            in out
        )

    def test_repo_scan_orphan_decorator_on_non_test_class(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = _fixture_root(tmp_path)
        _write(
            root / "tests" / "agent" / "test_x.py",
            '"""REQ-003."""\nimport pytest\n\n'
            "pytestmark = pytest.mark.contract\n\n"
            "@pytest.mark.repo_scan\n"
            "class Helper:\n"
            "    def test_a(self):\n        assert True\n",
        )

        assert _run(root, _baseline(root, [])) == 1
        out = capsys.readouterr().out
        assert "repo_scan-orphan-decorator: tests/agent/test_x.py" in out


@pytest.mark.repo_scan
def test_live_tree_reports_zero_repo_scan_findings(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The normalized live tree satisfies the boundary: zero hard findings, count line present.

    This def reads the live repository tree through the checker's own root, so per the section 6
    boundary it carries the `repo_scan` marker itself.
    """
    assert ctt.main([]) == 0
    out = capsys.readouterr().out
    assert "no findings" in out
    assert "repo_scan markers (report-only, never blocking):" in out


@pytest.mark.parametrize(
    ("changed", "expected"),
    [
        (["tests/test_a.py"], ["tests/test_a.py"]),
        (["tests/conftest.py", "tests/test_gone.py"], []),
        (["pyproject.toml"], ["tests/test_a.py", "tests/test_b.py"]),
        (
            ["tests/test_a.py", "tools/check_test_taxonomy.py"],
            ["tests/test_a.py", "tests/test_b.py"],
        ),
    ],
)
def test_changed_limits_the_scan_unless_a_verdict_input_changed(
    tmp_path: Path, changed: list[str], expected: list[str]
) -> None:
    for name in ("test_a.py", "test_b.py", "conftest.py"):
        _write(tmp_path / "tests" / name, "def test_x() -> None:\n    pass\n")

    modules = ctt.scan_modules(tmp_path, frozenset(), changed)

    assert [module.path for module in modules] == expected


def test_characterization_failures_become_warning_annotations() -> None:
    grouped = {
        "characterization": {"tests/a.py": [3, 2], "tests/b.py": [1, 0]},
        "contract": {"tests/c.py": [1, 1]},
    }

    assert ctt.render_annotations(grouped) == (
        "::warning file=tests/a.py::2 characterization failure(s), report-only\n"
    )
