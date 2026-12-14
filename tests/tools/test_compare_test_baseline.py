"""tests/tools/test_compare_test_baseline.py

Tests for tools/compare_test_baseline.py: JUnit XML reading (failure, fixture error,
collection error, teardown error), baseline validation, classification and exit codes,
the explicit update and add modes, and the unusable-input cases. The XML is synthetic.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import compare_test_baseline as ctb

_REASON = "issues/20260101-000000_example_known.md"


def _xml(tmp_path: Path, cases: list[str], name: str = "run.xml") -> Path:
    path = tmp_path / name
    path.write_text(
        '<?xml version="1.0"?><testsuites><testsuite name="pytest">'
        + "".join(cases)
        + "</testsuite></testsuites>",
        encoding="utf-8",
    )
    return path


def _ok(classname: str, name: str) -> str:
    return f'<testcase classname="{classname}" name="{name}"/>'


def _fail(classname: str, name: str) -> str:
    return f'<testcase classname="{classname}" name="{name}"><failure message="x"/></testcase>'


def _error(classname: str, name: str) -> str:
    return f'<testcase classname="{classname}" name="{name}"><error message="x"/></testcase>'


def _skip(classname: str, name: str) -> str:
    return f'<testcase classname="{classname}" name="{name}"><skipped message="x"/></testcase>'


def _baseline(tmp_path: Path, lines: list[str]) -> Path:
    path = tmp_path / "baseline.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _run(tmp_path: Path, xml: Path, baseline: Path, *extra: str) -> int:
    return ctb.main([str(xml), "--baseline", str(baseline), *extra])


def test_read_junit_collects_failure_fixture_error_and_collection_error(
    tmp_path: Path,
) -> None:
    xml = _xml(
        tmp_path,
        [
            _ok("pkg.test_a", "test_ok"),
            _fail("pkg.test_a", "test_bad[1.5]"),
            _error("pkg.test_a", "test_fx"),
            _error("", "pkg.sub.test_nested"),
        ],
    )

    result = ctb.read_junit(xml)

    assert result.failing == frozenset(
        {"pkg.test_a::test_bad[1.5]", "pkg.test_a::test_fx", "pkg.sub.test_nested"}
    )
    assert result.passed == frozenset({"pkg.test_a::test_ok"})
    assert result.total == 4


def test_read_junit_counts_a_teardown_error_of_a_passing_test_as_failing(
    tmp_path: Path,
) -> None:
    case = '<testcase classname="pkg.t" name="test_x"><error message="teardown"/></testcase>'
    xml = _xml(tmp_path, [case, _ok("pkg.t", "test_x")])

    result = ctb.read_junit(xml)

    assert result.failing == frozenset({"pkg.t::test_x"})
    assert result.passed == frozenset()


def test_read_junit_skipped_test_is_neither_failing_nor_passed(tmp_path: Path) -> None:
    result = ctb.read_junit(_xml(tmp_path, [_skip("pkg.t", "test_s")]))

    assert result.skipped == frozenset({"pkg.t::test_s"})
    assert result.failing == frozenset()
    assert result.passed == frozenset()


@pytest.mark.parametrize(
    "content", ["", "<not xml", '<testsuites><testsuite name="p"/></testsuites>']
)
def test_read_junit_rejects_unusable_files(tmp_path: Path, content: str) -> None:
    path = tmp_path / "bad.xml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ctb.InputError):
        ctb.read_junit(path)


def test_read_junit_rejects_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ctb.InputError):
        ctb.read_junit(tmp_path / "absent.xml")


def test_load_baseline_skips_comments_and_blank_lines(tmp_path: Path) -> None:
    path = _baseline(tmp_path, ["# header", "", f"pkg.t::test_a\t{_REASON}"])

    assert ctb.load_baseline(path) == {"pkg.t::test_a": _REASON}


@pytest.mark.parametrize(
    ("line", "line_no"),
    [
        ("pkg.t::test_a", 2),
        (f"\t{_REASON}", 2),
        ("pkg.t::test_a\tno issue path here", 2),
        ("pkg.t::test_a\t", 2),
    ],
)
def test_load_baseline_rejects_an_entry_without_a_valid_reason(
    tmp_path: Path, line: str, line_no: int
) -> None:
    path = _baseline(tmp_path, ["# header", line])

    with pytest.raises(ctb.BaselineError) as exc:
        ctb.load_baseline(path)

    assert exc.value.line_no == line_no


def test_load_baseline_rejects_a_duplicate_entry(tmp_path: Path) -> None:
    path = _baseline(
        tmp_path, [f"pkg.t::test_a\t{_REASON}", f"pkg.t::test_a\t{_REASON}"]
    )

    with pytest.raises(ctb.BaselineError):
        ctb.load_baseline(path)


def test_load_baseline_rejects_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ctb.InputError):
        ctb.load_baseline(tmp_path / "absent.txt")


def test_the_shipped_baseline_parses() -> None:
    # The shipped file may be empty (no known failure) or hold entries added with `--add`.
    # What the test guards is that every shipped line parses and each reason names an
    # issue path.
    entries = ctb.load_baseline(ctb.DEFAULT_BASELINE)
    for test_id, reason in entries.items():
        assert test_id.strip()
        assert ctb.ISSUE_PATH_RE.search(reason)


def test_known_failures_only_exit_zero_and_report_the_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_ok"), _fail("p.t", "test_known")])
    baseline = _baseline(tmp_path, [f"p.t::test_known\t{_REASON}"])

    code = _run(tmp_path, xml, baseline)

    assert code == 0
    assert "known failures: 1" in capsys.readouterr().out


def test_a_new_failure_exits_one_and_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml = _xml(tmp_path, [_fail("p.t", "test_known"), _fail("p.t", "test_new")])
    baseline = _baseline(tmp_path, [f"p.t::test_known\t{_REASON}"])

    code = _run(tmp_path, xml, baseline)

    assert code == 1
    out = capsys.readouterr().out
    assert "p.t::test_new" in out
    assert "known failures: 1" in out


def test_a_new_collection_error_exits_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_ok"), _error("", "p.sub.test_broken")])

    code = _run(tmp_path, xml, _baseline(tmp_path, ["# none"]))

    assert code == 1
    assert "p.sub.test_broken" in capsys.readouterr().out


def test_a_fixed_entry_is_reported_for_removal_and_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_was_known")])
    baseline = _baseline(tmp_path, [f"p.t::test_was_known\t{_REASON}"])

    code = _run(tmp_path, xml, baseline)

    assert code == 0
    out = capsys.readouterr().out
    assert "fixed" in out
    assert "p.t::test_was_known" in out


def test_an_entry_that_did_not_run_is_not_counted_as_fixed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_other"), _skip("p.t", "test_skipped")])
    baseline = _baseline(
        tmp_path, [f"p.t::test_absent\t{_REASON}", f"p.t::test_skipped\t{_REASON}"]
    )

    code = _run(tmp_path, xml, baseline)

    assert code == 0
    out = capsys.readouterr().out
    assert "not run" in out
    assert "p.t::test_absent" in out
    assert "p.t::test_skipped" in out
    assert "fixed" not in out


def test_an_invalid_baseline_exits_two(tmp_path: Path) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_ok")])

    assert _run(tmp_path, xml, _baseline(tmp_path, ["p.t::test_a\tno path"])) == 2


def test_an_unusable_xml_exits_two(tmp_path: Path) -> None:
    bad = tmp_path / "bad.xml"
    bad.write_text("<not xml", encoding="utf-8")

    assert _run(tmp_path, bad, _baseline(tmp_path, ["# none"])) == 2


def test_a_plain_run_leaves_the_baseline_byte_identical(tmp_path: Path) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_was_known")])
    baseline = _baseline(tmp_path, [f"p.t::test_was_known\t{_REASON}"])
    before = baseline.read_bytes()

    _run(tmp_path, xml, baseline)

    assert baseline.read_bytes() == before


def test_update_removes_only_fixed_entries_and_keeps_comments(tmp_path: Path) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_fixed"), _fail("p.t", "test_still")])
    baseline = _baseline(
        tmp_path,
        [
            "# keep me",
            f"p.t::test_fixed\t{_REASON}",
            f"p.t::test_still\t{_REASON}",
            f"p.t::test_absent\t{_REASON}",
        ],
    )

    code = _run(tmp_path, xml, baseline, "--update")

    assert code == 0
    assert baseline.read_text(encoding="utf-8").splitlines() == [
        "# keep me",
        f"p.t::test_still\t{_REASON}",
        f"p.t::test_absent\t{_REASON}",
    ]


def test_add_appends_an_entry_for_a_test_that_failed(tmp_path: Path) -> None:
    xml = _xml(tmp_path, [_fail("p.t", "test_new")])
    baseline = _baseline(tmp_path, ["# header"])

    code = _run(
        tmp_path,
        xml,
        baseline,
        "--add",
        "p.t::test_new",
        "--reason",
        f"tracked in {_REASON}",
    )

    assert code == 1
    assert baseline.read_text(encoding="utf-8").splitlines() == [
        "# header",
        f"p.t::test_new\ttracked in {_REASON}",
    ]


@pytest.mark.parametrize(
    ("test_id", "reason"),
    [
        ("p.t::test_passed", _REASON),
        ("p.t::test_new", "no issue path"),
        ("p.t::test_known", _REASON),
    ],
)
def test_add_refuses_an_unfailed_id_a_reason_without_issue_and_a_duplicate(
    tmp_path: Path, test_id: str, reason: str
) -> None:
    xml = _xml(
        tmp_path,
        [
            _ok("p.t", "test_passed"),
            _fail("p.t", "test_new"),
            _fail("p.t", "test_known"),
        ],
    )
    baseline = _baseline(tmp_path, [f"p.t::test_known\t{_REASON}"])
    before = baseline.read_bytes()

    code = _run(tmp_path, xml, baseline, "--add", test_id, "--reason", reason)

    assert code == 2
    assert baseline.read_bytes() == before


def test_add_requires_a_reason(tmp_path: Path) -> None:
    xml = _xml(tmp_path, [_fail("p.t", "test_new")])

    assert (
        _run(tmp_path, xml, _baseline(tmp_path, ["# header"]), "--add", "p.t::test_new")
        == 2
    )


def test_update_and_add_cannot_be_combined(tmp_path: Path) -> None:
    xml = _xml(tmp_path, [_fail("p.t", "test_new")])

    with pytest.raises(SystemExit) as exc:
        _run(
            tmp_path,
            xml,
            _baseline(tmp_path, ["# header"]),
            "--update",
            "--add",
            "p.t::test_new",
        )

    assert exc.value.code == 2


def test_dry_run_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml = _xml(tmp_path, [_ok("p.t", "test_fixed")])
    baseline = _baseline(tmp_path, [f"p.t::test_fixed\t{_REASON}"])
    before = baseline.read_bytes()

    code = _run(tmp_path, xml, baseline, "--update", "--dry-run")

    assert code == 0
    assert baseline.read_bytes() == before
    assert "test_fixed" in capsys.readouterr().out


# T-001 to T-004 (Plan 20261214-002207_basecmp001): the mapping, the rerun labels, the
# delegation, and the appended verdict block. The 24 functions above are unchanged.

_TESTPY = "/test/python"


class FakeRunner:
    """Records the runner calls; returns the code keyed by the last argv token."""

    def __init__(self, codes: dict[str, int] | None = None) -> None:
        self.codes = codes or {}
        self.calls: list[tuple[list[str], Path]] = []

    def __call__(self, argv: list[str], cwd: Path) -> int:
        self.calls.append((argv, cwd))
        return self.codes.get(argv[-1], 0)


def _tree(tmp_path: Path) -> Path:
    tree = tmp_path / "tree"
    tools = tree / "tests/tools"
    tools.mkdir(parents=True)
    for stem in (
        "test_a",
        "test_b",
        "test_x",
        "test_compare_test_baseline",
        "test_check_ci_results",
    ):
        (tools / f"{stem}.py").touch()
    return tree


def test_map_id_to_node_resolves_the_measured_shapes(tmp_path: Path) -> None:
    tree = _tree(tmp_path)
    tools = tree / "tests/tools"
    assert (
        ctb.map_id_to_node(tree, "tests.tools.test_compare_test_baseline::test_x")
        == f"{tools / 'test_compare_test_baseline.py'}::test_x"
    )
    assert (
        ctb.map_id_to_node(
            tree, "tests.tools.test_check_ci_results.TestAllowlist::test_y"
        )
        == f"{tools / 'test_check_ci_results.py'}::TestAllowlist::test_y"
    )
    assert (
        ctb.map_id_to_node(tree, "tests.tools.test_x::test_y[case]")
        == f"{tools / 'test_x.py'}::test_y[case]"
    )
    assert ctb.map_id_to_node(tree, "tests.tools.test_x") == str(tools / "test_x.py")
    assert ctb.map_id_to_node(tree, "tests.tools.test_missing::test_z") is None
    assert ctb.map_id_to_node(tree, "::test_z") is None


@pytest.mark.parametrize(
    ("exit_code", "label"),
    [
        (0, "passes alone"),
        (1, "reproduces"),
        (2, "unclassified"),
        (3, "unclassified"),
        (4, "unclassified"),
        (5, "unclassified"),
    ],
)
def test_rerun_alone_label_comes_from_the_exit_code(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    exit_code: int,
    label: str,
) -> None:
    tree = _tree(tmp_path)
    node = f"{tree / 'tests/tools/test_a.py'}::test_1"
    fake = FakeRunner({node: exit_code})
    monkeypatch.setattr(ctb, "runner", fake)
    monkeypatch.setattr(ctb, "REPO_ROOT", tree)
    xml = _xml(tmp_path, [_fail("tests.tools.test_a", "test_1")])
    baseline = _baseline(tmp_path, [])

    code = _run(tmp_path, xml, baseline, "--rerun-alone", "--python", _TESTPY)

    assert code == 1
    out = capsys.readouterr().out
    assert out.startswith(
        "new failures:\n  tests.tools.test_a::test_1\nknown failures: 0\n"
    )
    assert f"verdicts (rerun alone):\n  tests.tools.test_a::test_1: {label}\n" in out
    assert out.endswith(
        f"classification (rerun alone): passes alone {1 if label == 'passes alone' else 0}, reproduces {1 if label == 'reproduces' else 0}, unclassified {1 if label == 'unclassified' else 0}\n"
    )
    assert fake.calls == [([_TESTPY, "-m", "pytest", "-p", "no:randomly", node], tree)]
    assert baseline.read_bytes() == ("\n".join([]) + "\n").encode()


def test_rerun_alone_runs_once_per_new_id_serially_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    tree = _tree(tmp_path)
    node_b = f"{tree / 'tests/tools/test_b.py'}::test_2"
    node_a = f"{tree / 'tests/tools/test_a.py'}::test_1"
    fake = FakeRunner({node_b: 1, node_a: 0})
    monkeypatch.setattr(ctb, "runner", fake)
    monkeypatch.setattr(ctb, "REPO_ROOT", tree)
    xml = _xml(
        tmp_path,
        [_fail("tests.tools.test_b", "test_2"), _fail("tests.tools.test_a", "test_1")],
    )
    baseline = _baseline(tmp_path, [])

    assert _run(tmp_path, xml, baseline, "--rerun-alone", "--python", _TESTPY) == 1
    assert [call[0][-1] for call in fake.calls] == [
        node_a,
        node_b,
    ]  # sorted, one run each
    assert all(
        "-n" not in argv and "--deselect" not in argv and "-x" not in argv
        for argv, _ in fake.calls
    )
    assert baseline.read_text(encoding="utf-8") == "\n"


def test_at_ref_delegates_and_labels_from_the_written_xml(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tree = _tree(tmp_path)

    class DelegatingRunner(FakeRunner):
        def __call__(self, argv: list[str], cwd: Path) -> int:
            self.calls.append((argv, cwd))
            xml_path = Path(argv[argv.index("--junitxml") + 1])
            xml_path.write_text(
                '<?xml version="1.0"?><testsuites><testsuite name="pytest">'
                + _fail("tests.tools.test_a", "test_1")
                + _ok("tests.tools.test_b", "test_2")
                + "</testsuite></testsuites>",
                encoding="utf-8",
            )
            return 1

    fake = DelegatingRunner()
    monkeypatch.setattr(ctb, "runner", fake)
    monkeypatch.setattr(ctb, "REPO_ROOT", tree)
    xml = _xml(
        tmp_path,
        [
            _fail("tests.tools.test_a", "test_1"),
            _fail("tests.tools.test_b", "test_2"),
            _fail("tests.tools.test_missing", "test_z"),
        ],
        name="run.xml",
    )
    baseline = _baseline(tmp_path, [])

    code = _run(tmp_path, xml, baseline, "--at-ref", "--python", _TESTPY)
    out = capsys.readouterr().out
    assert code == 1
    argv = fake.calls[0][0]
    node_a = f"{tree / 'tests/tools/test_a.py'}::test_1"
    node_b = f"{tree / 'tests/tools/test_b.py'}::test_2"
    assert argv[:3] == [_TESTPY, "tools/run_tests_at_ref.py", "HEAD"]
    assert argv[3:5] == [node_a, node_b]  # the ids are mapped to node ids, sorted
    assert "test_missing" not in " ".join(argv)  # an unmappable id is never sent
    assert argv[5] == "--junitxml"
    xml_path = Path(argv[6])
    assert xml_path.is_absolute() and str(tree) not in str(
        xml_path
    )  # the scratch rule keeps it out of the tree
    assert "  tests.tools.test_a::test_1: also fails at HEAD" in out
    assert "  tests.tools.test_b::test_2: passes at HEAD" in out
    assert "  tests.tools.test_missing::test_z: unclassified" in out
    assert out.endswith(
        "classification (at HEAD): also fails at HEAD 1, passes at HEAD 1, unclassified 1\n"
    )


def test_at_ref_child_environment_failure_exits_2(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tree = _tree(tmp_path)
    monkeypatch.setattr(ctb, "runner", lambda argv, cwd: 2)
    monkeypatch.setattr(ctb, "REPO_ROOT", tree)
    xml = _xml(tmp_path, [_fail("tests.tools.test_a", "test_1")])
    baseline = _baseline(tmp_path, [])

    assert _run(tmp_path, xml, baseline, "--at-ref", "--python", _TESTPY) == 2
    assert "exited 2" in capsys.readouterr().err


def test_default_path_prints_the_current_report_and_spawns_nothing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def never_called(argv: list[str], cwd: Path) -> int:
        raise AssertionError("the default run must not spawn a process")

    monkeypatch.setattr(ctb, "runner", never_called)
    xml = _xml(tmp_path, [_fail("tests.tools.test_a", "test_1")])
    baseline = _baseline(tmp_path, [f"tests.tools.test_a::test_1\t{_REASON}"])

    code = _run(tmp_path, xml, baseline)
    assert code == 0
    assert capsys.readouterr().out == "known failures: 1\n"


def test_verdict_block_combinations(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tree = _tree(tmp_path)
    node = f"{tree / 'tests/tools/test_a.py'}::test_1"
    fake = FakeRunner({node: 0})
    monkeypatch.setattr(ctb, "runner", fake)
    monkeypatch.setattr(ctb, "REPO_ROOT", tree)
    xml = _xml(tmp_path, [_fail("tests.tools.test_a", "test_1")])
    baseline = _baseline(tmp_path, [])

    # --rerun-alone alone
    assert _run(tmp_path, xml, baseline, "--rerun-alone", "--python", _TESTPY) == 1
    out = capsys.readouterr().out
    assert out == (
        "new failures:\n  tests.tools.test_a::test_1\nknown failures: 0\n"
        "verdicts (rerun alone):\n  tests.tools.test_a::test_1: passes alone\n"
        "classification (rerun alone): passes alone 1, reproduces 0, unclassified 0\n"
    )

    # --at-ref alone: the delegation writes an XML the stand-in supplies
    def writer(argv: list[str], cwd: Path) -> int:
        if "--junitxml" not in argv:
            return 0  # a rerun call; the XML branch below is only for the delegation
        Path(argv[argv.index("--junitxml") + 1]).write_text(
            '<?xml version="1.0"?><testsuites><testsuite name="pytest">'
            + _fail("tests.tools.test_a", "test_1")
            + "</testsuite></testsuites>",
            encoding="utf-8",
        )
        return 1

    monkeypatch.setattr(ctb, "runner", writer)
    assert _run(tmp_path, xml, baseline, "--at-ref", "--python", _TESTPY) == 1
    out = capsys.readouterr().out
    assert (
        "classification (at HEAD): also fails at HEAD 1, passes at HEAD 0, unclassified 0\n"
        in out
    )
    assert "classification (rerun alone)" not in out

    # both options: two blocks, in the order the Plan lists them
    monkeypatch.setattr(ctb, "runner", writer)
    assert (
        _run(tmp_path, xml, baseline, "--rerun-alone", "--at-ref", "--python", _TESTPY)
        == 1
    )
    out = capsys.readouterr().out
    assert "verdicts (rerun alone):" in out and "verdicts (at HEAD):" in out
    assert out.index("verdicts (rerun alone):") < out.index("verdicts (at HEAD):")
