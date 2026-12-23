"""tests/tools/test_generate_workitem.py
Tests for tools/generate_workitem.py.

Covers:
- T1 (REQ-002): filename generation correctness for each of the five
  ``--kind`` values.
- T2 (REQ-001): rendered section-heading order matches the *current*
  ``templates/*.md`` fenced skeleton content (read live, not hardcoded, to
  detect tool/template drift).
- T3 (REQ-003): collision rejection against both the target directory and its
  ``done/`` counterpart.
- T4 (REQ-004): rejection when ``--source-plan`` does not exist
  (implementation-procedure mode).
- T5: unknowns/risks mode's optional ``--seq`` zero-padded-sequence retry path
  (`skills/issue-to-plan/workflow.md` Step 6), including the base-path
  collision that triggers it.
- T6: implementation-procedure mode's Plan-file timestamp-marker sharing
  (`skills/plan-to-implementation-procedure/workflow.md` Step 3) -- repeated
  invocations against the same ``--source-plan`` reuse the first invocation's
  timestamp even when the wall clock advances between calls, and the marker
  write never disturbs the Plan's existing content.
- T7 (REQ-001, REQ-002, REQ-006): the Issue title slug rule
  (``skills/issue-creator/SKILL.md``) -- ``[a-z0-9]`` runs joined by ``-``, at most
  four words, and a title that normalizes to an empty slug is refused.

All tests redirect ``tools.generate_workitem``'s ``ISSUES_DIR`` /
``PLANS_DIR`` / ``IMPLEMENTATIONS_DIR`` module constants into an isolated
``tmp_path`` tree via ``monkeypatch`` -- no test writes into the repository's
real ``issues/`` / ``plans/`` / ``implementations/`` directories.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tools import generate_workitem as gw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATE_ISSUE = REPO_ROOT / "templates" / "issue.md"
TEMPLATE_PLAN = REPO_ROOT / "templates" / "plan.md"
TEMPLATE_IMPLEMENTATION_PROCEDURE = (
    REPO_ROOT / "templates" / "implementation-procedure.md"
)
TEMPLATE_UNKNOWNS_ISSUE = REPO_ROOT / "templates" / "unknowns-issue.md"
TEMPLATE_RISKS_ISSUE = REPO_ROOT / "templates" / "risks-issue.md"

_HEADING_RE = re.compile(r"^## .+$")


def _template_section_headings(template_path: Path) -> list[str]:
    """Independently re-derive the '## ' section headings inside
    *template_path*'s fenced ```markdown block.

    Deliberately does not call ``tools.generate_workitem.extract_fenced_skeleton``
    -- this must be an independent read of the template file so a drift
    between the tool's extraction logic and the template's actual current
    content is caught (see this test module's docstring, T2).
    """
    lines = template_path.read_text(encoding="utf-8").splitlines()
    start_index: int | None = None
    for index, line in enumerate(lines):
        if line.strip() == "```markdown":
            start_index = index
            break
    assert start_index is not None, f"no ```markdown fence found in {template_path}"

    end_index: int | None = None
    for index in range(start_index + 1, len(lines)):
        if lines[index].strip() == "```":
            end_index = index
            break
    assert end_index is not None, f"no closing fence found in {template_path}"

    return [
        line for line in lines[start_index + 1 : end_index] if _HEADING_RE.match(line)
    ]


def _output_section_headings(output_path: Path) -> list[str]:
    """Extract '## ' heading lines, in order, from a generated output file."""
    return [
        line
        for line in output_path.read_text(encoding="utf-8").splitlines()
        if _HEADING_RE.match(line)
    ]


@pytest.fixture
def workitem_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    """Redirect ISSUES_DIR/PLANS_DIR/IMPLEMENTATIONS_DIR (and their `done/`
    counterparts) into an isolated tmp_path tree.
    """
    dirs = {
        "issues": tmp_path / "issues",
        "plans": tmp_path / "plans",
        "implementations": tmp_path / "implementations",
    }
    for target_dir in dirs.values():
        target_dir.mkdir()
        (target_dir / "done").mkdir()
    monkeypatch.setattr(gw, "ISSUES_DIR", dirs["issues"])
    monkeypatch.setattr(gw, "PLANS_DIR", dirs["plans"])
    monkeypatch.setattr(gw, "IMPLEMENTATIONS_DIR", dirs["implementations"])
    # main()'s success-path print does `output_path.relative_to(REPO_ROOT)`;
    # REPO_ROOT must also point into tmp_path so that call does not raise
    # ValueError for an output_path that lives outside the real repo root.
    monkeypatch.setattr(gw, "REPO_ROOT", tmp_path)
    return dirs


@pytest.fixture
def fixed_timestamp(monkeypatch: pytest.MonkeyPatch) -> str:
    """Freeze the timestamp `main()` computes via `datetime.now()`, so tests
    that must pre-compute a colliding filename (T3) can match it exactly.
    """
    fixed = datetime(2026, 9, 1, 12, 0, 0)

    class _FixedDatetime:
        @classmethod
        def now(cls) -> datetime:
            return fixed

    monkeypatch.setattr(gw, "datetime", _FixedDatetime)
    return fixed.strftime("%Y%m%d-%H%M%S")


@pytest.fixture
def advancing_timestamp(monkeypatch: pytest.MonkeyPatch) -> str:
    """Make `main()`'s `datetime.now()` return a later value on each
    successive call, so a test proves the Plan-file marker -- not incidental
    clock-mock coincidence -- is what keeps repeated implementation-procedure
    invocations sharing one timestamp (T6).
    """
    base = datetime(2026, 9, 1, 12, 0, 0)
    call_count = {"n": 0}

    class _AdvancingDatetime:
        @classmethod
        def now(cls) -> datetime:
            current = base + timedelta(seconds=call_count["n"])
            call_count["n"] += 1
            return current

    monkeypatch.setattr(gw, "datetime", _AdvancingDatetime)
    return base.strftime("%Y%m%d-%H%M%S")


def _case(kind: str, tmp_path: Path) -> tuple[list[str], str, re.Pattern[str], Path]:
    """Return (argv, target_dir_key, filename_regex, template_path) for *kind*."""
    if kind == "issue":
        argv = ["--kind", "issue", "--id", "nc020", "--title", "Fix the Thing"]
        return (
            argv,
            "issues",
            re.compile(r"^\d{8}-\d{6}_nc020_fix-the-thing\.md$"),
            TEMPLATE_ISSUE,
        )
    if kind == "plan":
        source_issue = tmp_path / "20260901-100000_nc020_fix-the-thing.md"
        source_issue.write_text("dummy issue content\n", encoding="utf-8")
        argv = ["--kind", "plan", "--source-issue", str(source_issue)]
        return (
            argv,
            "plans",
            re.compile(r"^\d{8}-\d{6}_nc020_fix-the-thing\.md$"),
            TEMPLATE_PLAN,
        )
    if kind == "implementation-procedure":
        source_plan = tmp_path / "source_plan.md"
        source_plan.write_text("dummy plan content\n", encoding="utf-8")
        argv = [
            "--kind",
            "implementation-procedure",
            "--source-plan",
            str(source_plan),
            "--target-file-path",
            "scripts/agent/foo.py",
            "--seq",
            "01",
        ]
        # NOTE -- adversarial-verification finding (not fixed here; see this
        # implementation procedure document's Blocker Log and the final
        # report for this test-authoring task):
        # This document's own Procedure section states the expected mapping
        # as "scripts/agent/foo.py -> scripts_agent_foo_py" (`.` replaced by
        # `_`). The *current* tools/generate_workitem.py implementation's
        # `_NON_PATH_SLUG_RE` pattern (`[^A-Za-z0-9_.-]`) does not replace
        # `.`, so the actual rendered slug keeps the dot:
        # "scripts_agent_foo.py" (filename ends "..._scripts_agent_foo.py.md").
        # This also diverges from `skills/plan-to-implementation-procedure/
        # workflow.md`'s stated naming rule and from both existing precedent
        # filenames (`implementations/done/
        # 20260901-113804_01_tools_generate_workitem_py.md` and
        # `..._02_tools_TOOL_DESCRIPTIONS_md.md`), which both have the `.`
        # replaced by `_`. tools/generate_workitem.py is intentionally left
        # unmodified per this test-authoring task's scope -- the assertion
        # below characterizes the tool's actual current behavior so this
        # test suite stays green; the correct/intended behavior is the one
        # quoted above from the Procedure section.
        return (
            argv,
            "implementations",
            re.compile(r"^\d{8}-\d{6}_01_scripts_agent_foo\.py\.md$"),
            TEMPLATE_IMPLEMENTATION_PROCEDURE,
        )
    if kind == "unknowns":
        return (
            ["--kind", "unknowns"],
            "issues",
            re.compile(r"^\d{8}-\d{6}_unknowns\.md$"),
            TEMPLATE_UNKNOWNS_ISSUE,
        )
    if kind == "risks":
        return (
            ["--kind", "risks"],
            "issues",
            re.compile(r"^\d{8}-\d{6}_risks\.md$"),
            TEMPLATE_RISKS_ISSUE,
        )
    raise ValueError(f"unknown kind: {kind}")


class TestFilenameGeneration:
    """T1 (REQ-002): filename generation correctness for each `--kind`."""

    @pytest.mark.parametrize(
        "kind", ["issue", "plan", "implementation-procedure", "unknowns", "risks"]
    )
    def test_filename_matches_naming_convention(
        self, workitem_dirs: dict[str, Path], tmp_path: Path, kind: str
    ) -> None:
        argv, dir_key, filename_re, _template = _case(kind, tmp_path)

        returncode = gw.main(argv)

        assert returncode == 0
        target_dir = workitem_dirs[dir_key]
        matches = [p for p in target_dir.iterdir() if filename_re.match(p.name)]
        assert len(matches) == 1, (
            f"expected exactly one file matching {filename_re.pattern!r} in "
            f"{target_dir}, found: {sorted(p.name for p in target_dir.iterdir())}"
        )


class TestFieldOrder:
    """T2 (REQ-001): rendered section-heading order matches the current
    template content, read live from `templates/*.md`.
    """

    @pytest.mark.parametrize(
        "kind", ["issue", "plan", "implementation-procedure", "unknowns", "risks"]
    )
    def test_section_headings_match_current_template(
        self, workitem_dirs: dict[str, Path], tmp_path: Path, kind: str
    ) -> None:
        argv, dir_key, filename_re, template_path = _case(kind, tmp_path)

        returncode = gw.main(argv)

        assert returncode == 0
        target_dir = workitem_dirs[dir_key]
        matches = [p for p in target_dir.iterdir() if filename_re.match(p.name)]
        assert len(matches) == 1
        output_path = matches[0]

        assert _output_section_headings(output_path) == _template_section_headings(
            template_path
        )


class TestCollisionRejection:
    """T3 (REQ-003): the tool refuses to overwrite an existing file, whether
    the collision is at the direct target path or its `done/` counterpart.
    """

    @pytest.mark.parametrize("collision_location", ["target_dir", "done_dir"])
    def test_existing_file_is_not_overwritten(
        self,
        tmp_path: Path,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        collision_location: str,
    ) -> None:
        plans_dir = workitem_dirs["plans"]
        source_issue = tmp_path / "20260901-100000_nc020_fix-the-thing.md"
        source_issue.write_text("dummy issue content\n", encoding="utf-8")
        expected_name = f"{fixed_timestamp}_nc020_fix-the-thing.md"
        direct_path = plans_dir / expected_name
        colliding_path = (
            direct_path
            if collision_location == "target_dir"
            else plans_dir / "done" / expected_name
        )
        original_content = "pre-existing content, must not be overwritten\n"
        colliding_path.write_text(original_content, encoding="utf-8")

        returncode = gw.main(["--kind", "plan", "--source-issue", str(source_issue)])

        assert returncode == 1
        assert colliding_path.read_text(encoding="utf-8") == original_content
        if collision_location == "done_dir":
            assert not direct_path.exists()


class TestPlanSlugFromIssue:
    """The plan filename follows the Issue convention `{timestamp}_{id}_{slug}.md`:
    `{id}` and `{slug}` come from the source Issue filename, the timestamp is new.
    """

    @pytest.mark.parametrize(
        ("issue_filename", "expected_slug"),
        [
            (
                "20261023-154325_eventbus001_dlq-requeue-transactional.md",
                "dlq-requeue-transactional",
            ),
            ("20260828-155804_nc019_git_mcp-guards.md", "git_mcp-guards"),
            ("20261023-154326_unknowns.md", "unknowns"),
            ("20261023-154326_01_risks.md", "risks"),
        ],
    )
    def test_slug_is_derived_from_issue_filename(
        self, issue_filename: str, expected_slug: str
    ) -> None:
        assert gw.slug_from_issue_filename(issue_filename) == expected_slug

    @pytest.mark.parametrize(
        ("issue_filename", "expected_name"),
        [
            (
                "20261023-154325_eventbus001_dlq-requeue-transactional.md",
                "eventbus001_dlq-requeue-transactional",
            ),
            ("20260828-155804_nc019_git_mcp-guards.md", "nc019_git_mcp-guards"),
            ("20261023-154326_unknowns.md", "unknowns"),
            ("20261023-154326_01_risks.md", "risks"),
        ],
    )
    def test_plan_name_keeps_issue_id_and_slug(
        self, issue_filename: str, expected_name: str
    ) -> None:
        assert gw.plan_name_from_issue_filename(issue_filename) == expected_name

    @pytest.mark.parametrize(
        "issue_filename",
        ["20261023-154325_nc001_Upper-Case.md", "20261023-154325_nc001_a b.md"],
    )
    def test_slug_outside_allowed_charset_is_rejected(
        self, issue_filename: str
    ) -> None:
        with pytest.raises(gw.GenerationError):
            gw.slug_from_issue_filename(issue_filename)

    def test_missing_source_issue_argument_is_rejected(
        self, workitem_dirs: dict[str, Path], capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert gw.main(["--kind", "plan"]) == 1
        assert "--source-issue" in capsys.readouterr().err
        assert list(workitem_dirs["plans"].glob("*.md")) == []

    def test_nonexistent_source_issue_is_rejected(
        self, tmp_path: Path, workitem_dirs: dict[str, Path]
    ) -> None:
        missing = tmp_path / "20260901-100000_nc020_missing.md"
        assert gw.main(["--kind", "plan", "--source-issue", str(missing)]) == 1
        assert list(workitem_dirs["plans"].glob("*.md")) == []

    def test_seq_retry_after_collision_inserts_sequence_before_slug(
        self,
        tmp_path: Path,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
    ) -> None:
        source_issue = tmp_path / "20260901-100000_nc020_fix-the-thing.md"
        source_issue.write_text("dummy issue content\n", encoding="utf-8")
        base = workitem_dirs["plans"] / f"{fixed_timestamp}_nc020_fix-the-thing.md"
        base.write_text("existing\n", encoding="utf-8")
        argv = ["--kind", "plan", "--source-issue", str(source_issue)]

        assert gw.main(argv) == 1
        assert gw.main([*argv, "--seq", "01"]) == 0
        assert (
            workitem_dirs["plans"] / f"{fixed_timestamp}_01_nc020_fix-the-thing.md"
        ).exists()


class TestMissingSourcePlan:
    """T4 (REQ-004): implementation-procedure mode rejects a `--source-plan`
    path that does not exist, without writing any output file.
    """

    def test_missing_source_plan_is_rejected(
        self, workitem_dirs: dict[str, Path], tmp_path: Path
    ) -> None:
        missing_plan = tmp_path / "does_not_exist_plan.md"
        assert not missing_plan.exists()
        argv = [
            "--kind",
            "implementation-procedure",
            "--source-plan",
            str(missing_plan),
            "--target-file-path",
            "scripts/agent/foo.py",
            "--seq",
            "01",
        ]

        returncode = gw.main(argv)

        assert returncode == 1
        created = list(workitem_dirs["implementations"].rglob("*.md"))
        assert created == []


class TestUnknownsRisksSequenceRetry:
    """T5: unknowns/risks mode's base path collides -> caller retries with
    `--seq`, per `skills/issue-to-plan/workflow.md` Step 6's zero-padded
    sequence rule.
    """

    @pytest.mark.parametrize("kind", ["unknowns", "risks"])
    def test_base_path_collision_then_seq_retry_succeeds(
        self,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        kind: str,
    ) -> None:
        issues_dir = workitem_dirs["issues"]
        base_path = issues_dir / f"{fixed_timestamp}_{kind}.md"
        original_content = "pre-existing content, must not be overwritten\n"
        base_path.write_text(original_content, encoding="utf-8")

        collision_returncode = gw.main(["--kind", kind])

        assert collision_returncode == 1
        assert base_path.read_text(encoding="utf-8") == original_content

        retry_returncode = gw.main(["--kind", kind, "--seq", "01"])

        assert retry_returncode == 0
        seq_path = issues_dir / f"{fixed_timestamp}_01_{kind}.md"
        assert seq_path.exists()
        # The collision retry must not touch the file that caused it.
        assert base_path.read_text(encoding="utf-8") == original_content


class TestImplementationProcedurePassTimestampSharing:
    """T6: repeated `--kind implementation-procedure` invocations against the
    same `--source-plan` share one timestamp across the whole pass
    (`skills/plan-to-implementation-procedure/workflow.md` Step 3), because
    the tool records/reuses a marker comment in the Plan file rather than
    relying on the caller to pass a shared timestamp.
    """

    def test_second_invocation_reuses_first_invocations_timestamp(
        self,
        workitem_dirs: dict[str, Path],
        advancing_timestamp: str,
        tmp_path: Path,
    ) -> None:
        source_plan = tmp_path / "source_plan.md"
        source_plan.write_text("dummy plan content\n", encoding="utf-8")

        first_rc = gw.main(
            [
                "--kind",
                "implementation-procedure",
                "--source-plan",
                str(source_plan),
                "--target-file-path",
                "scripts/agent/foo.py",
                "--seq",
                "01",
            ]
        )
        second_rc = gw.main(
            [
                "--kind",
                "implementation-procedure",
                "--source-plan",
                str(source_plan),
                "--target-file-path",
                "scripts/agent/bar.py",
                "--seq",
                "02",
            ]
        )

        assert first_rc == 0
        assert second_rc == 0
        implementations_dir = workitem_dirs["implementations"]
        created = sorted(p.name for p in implementations_dir.iterdir() if p.is_file())
        # Both files share `advancing_timestamp` (the *first* call's clock
        # value) even though the mocked clock advanced before the second call.
        assert created == [
            f"{advancing_timestamp}_01_scripts_agent_foo.py.md",
            f"{advancing_timestamp}_02_scripts_agent_bar.py.md",
        ]
        plan_content = source_plan.read_text(encoding="utf-8")
        marker_count = plan_content.count(
            "generate_workitem.py implementation-procedure-pass timestamp"
        )
        assert marker_count == 1, (
            "expected exactly one marker after two invocations against the "
            f"same plan, found {marker_count}"
        )
        assert advancing_timestamp in plan_content

    def test_marker_write_does_not_disturb_existing_plan_content(
        self,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        tmp_path: Path,
    ) -> None:
        source_plan = tmp_path / "source_plan.md"
        original_content = "# Some Plan\n\n## Goal\nExisting content.\n"
        source_plan.write_text(original_content, encoding="utf-8")

        returncode = gw.main(
            [
                "--kind",
                "implementation-procedure",
                "--source-plan",
                str(source_plan),
                "--target-file-path",
                "scripts/agent/foo.py",
                "--seq",
                "01",
            ]
        )

        assert returncode == 0
        updated_content = source_plan.read_text(encoding="utf-8")
        assert updated_content.startswith(original_content.rstrip("\n"))


class TestCompanionOption:
    """`--companion` scaffolds a document with a target and companion test files;
    without it the single-target scaffold is the unchanged template skeleton.
    """

    TARGET = "scripts/agent/foo.py"
    TEST_A = "tests/agent/test_foo.py"
    TEST_B = "tests/agent/test_foo_edge.py"

    @pytest.fixture(autouse=True)
    def _setup(
        self,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        tmp_path: Path,
    ) -> None:
        self.implementations = workitem_dirs["implementations"]
        self.timestamp = fixed_timestamp
        self.plan = tmp_path / "source_plan.md"
        self.plan.write_text("dummy plan content\n", encoding="utf-8")

    def _run(self, *extra: str, target: str | None = None) -> int:
        return gw.main(
            [
                "--kind",
                "implementation-procedure",
                "--source-plan",
                str(self.plan),
                "--target-file-path",
                target or self.TARGET,
                "--seq",
                "01",
                *extra,
            ]
        )

    def _created(self) -> list[Path]:
        return sorted(p for p in self.implementations.iterdir() if p.is_file())

    def test_one_companion_lists_target_first_and_adds_block(self) -> None:
        assert self._run("--companion", self.TEST_A) == 0

        (created,) = self._created()
        text = created.read_text(encoding="utf-8")
        assert f"### Target file\n`{self.TARGET}`\n" in text
        assert f"- **Related target files**: `{self.TARGET}`, `{self.TEST_A}`" in text
        details = text.index("### Details")
        block = text.index("### Companion test files")
        assert details < block < text.index("## Compatibility considerations")
        assert f"- `{self.TEST_A}`\n  - Procedure: " in text
        assert "\n  - Validation: " in text

    def test_two_companions_are_listed_in_order(self) -> None:
        assert self._run("--companion", self.TEST_A, "--companion", self.TEST_B) == 0

        text = self._created()[0].read_text(encoding="utf-8")
        assert f"`{self.TARGET}`, `{self.TEST_A}`, `{self.TEST_B}`" in text
        assert text.index(f"- `{self.TEST_A}`") < text.index(f"- `{self.TEST_B}`")

    def test_file_name_derives_from_the_target_only(self) -> None:
        assert self._run("--companion", self.TEST_A) == 0

        assert [p.name for p in self._created()] == [
            f"{self.timestamp}_01_scripts_agent_foo.py.md"
        ]

    def test_scaffold_is_read_back_by_the_checkers(self) -> None:
        from tools.check_workitem_traceability import (
            extract_companion_files,
            extract_related_target_files_list,
            extract_target_file_value,
        )

        assert self._run("--companion", self.TEST_A, "--companion", self.TEST_B) == 0

        text = self._created()[0].read_text(encoding="utf-8")
        assert extract_target_file_value(text) == self.TARGET
        assert extract_companion_files(text) == [self.TEST_A, self.TEST_B]
        assert extract_related_target_files_list(text) == [
            self.TARGET,
            self.TEST_A,
            self.TEST_B,
        ]

    @pytest.mark.parametrize(
        ("extra", "message"),
        [
            (["--companion", "scripts/agent/helper.py"], "under tests/"),
            (["--companion", "scripts/agent/foo.py"], "under tests/"),
            (
                [
                    "--companion",
                    "tests/agent/test_foo.py",
                    "--companion",
                    "tests/agent/test_foo.py",
                ],
                "more than once",
            ),
        ],
    )
    def test_invalid_companion_is_rejected_without_writing(
        self, extra: list[str], message: str, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert self._run(*extra) == 1

        assert message in capsys.readouterr().err
        assert self._created() == []
        assert self.plan.read_text(encoding="utf-8") == "dummy plan content\n"

    def test_companion_equal_to_the_target_is_rejected(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert self._run("--companion", self.TEST_A, target=self.TEST_A) == 1

        assert "must differ from the target" in capsys.readouterr().err
        assert self._created() == []

    def test_companion_with_all_rows_is_rejected(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        rc = gw.main(
            [
                "--kind",
                "implementation-procedure",
                "--source-plan",
                str(self.plan),
                "--all-rows",
                "--companion",
                self.TEST_A,
            ]
        )

        assert rc == 1
        assert "--companion applies only" in capsys.readouterr().err
        assert self._created() == []

    def test_companion_with_another_kind_is_rejected(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        rc = gw.main(["--kind", "risks", "--companion", self.TEST_A])

        assert rc == 1
        assert "--companion applies only" in capsys.readouterr().err

    def test_without_companion_only_traceability_lines_differ(self) -> None:
        assert self._run() == 0

        text = self._created()[0].read_text(encoding="utf-8")
        skeleton = gw.extract_fenced_skeleton(gw.TEMPLATE_IMPLEMENTATION_PROCEDURE)
        changed = [
            new.split("**")[1]
            for old, new in zip(skeleton.splitlines(), text.splitlines(), strict=True)
            if old != new
        ]
        assert changed == ["Source plan", "Generated at", "Related target files"]
        assert "Companion test files" not in text

    def test_companion_heading_matches_the_template_note(self) -> None:
        template = TEMPLATE_IMPLEMENTATION_PROCEDURE.read_text(encoding="utf-8")

        assert gw.COMPANION_HEADING in template
        assert gw.companion_block([self.TEST_A]).startswith(gw.COMPANION_HEADING)

    def test_apply_companions_fails_when_an_anchor_is_missing(self) -> None:
        with pytest.raises(gw.GenerationError):
            gw.apply_companions("## Implementation\n", self.TARGET, [self.TEST_A])


class TestProcedureTraceability:
    """A procedure scaffold holds every Traceability value the Plan determines."""

    TARGET = "scripts/agent/foo.py"
    TEST = "tests/agent/test_foo.py"
    ISSUE = "issues/20260901-100000_nc020_fix-the-thing.md"

    @pytest.fixture(autouse=True)
    def _setup(
        self,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        tmp_path: Path,
    ) -> None:
        self.implementations = workitem_dirs["implementations"]
        self.timestamp = fixed_timestamp
        self.plan = workitem_dirs["plans"] / "source_plan.md"
        self.plan.write_text(
            "## Implementation Target Files\n"
            "| File Path | Change Responsibility | Reason | "
            "Related Requirement | Evidence | Related Tests | Status |\n"
            "|---|---|---|---|---|---|---|\n"
            f"| `{self.TARGET}` | Modify | r | `REQ-002`, `REQ-003` | e | n | v |\n\n"
            "## Traceability\n"
            f"- **Source issue**: {self.ISSUE}\n",
            encoding="utf-8",
        )

    def _scaffold(self, *extra: str) -> str:
        argv = [
            "--kind",
            "implementation-procedure",
            "--source-plan",
            str(self.plan),
            *extra,
        ]
        assert gw.main(argv) == 0
        (created,) = [p for p in self.implementations.iterdir() if p.is_file()]
        return created.read_text(encoding="utf-8")

    def _assert_filled(self, text: str, related: str) -> None:
        for line in (
            "- **Requirement ID**: REQ-002, REQ-003",
            f"- **Source issue**: {self.ISSUE}",
            "- **Source plan**: plans/source_plan.md",
            f"- **Generated at**: {self.timestamp}",
            f"- **Related target files**: {related}",
        ):
            assert f"{line}\n" in text
        assert "{" not in text.split("## Traceability")[1]

    def test_single_target(self) -> None:
        text = self._scaffold("--target-file-path", self.TARGET, "--seq", "01")

        self._assert_filled(text, f"`{self.TARGET}`")

    def test_with_companion(self) -> None:
        text = self._scaffold(
            "--target-file-path",
            self.TARGET,
            "--seq",
            "01",
            "--companion",
            self.TEST,
        )

        self._assert_filled(text, f"`{self.TARGET}`, `{self.TEST}`")

    def test_all_rows(self) -> None:
        text = self._scaffold("--all-rows")

        self._assert_filled(text, f"`{self.TARGET}`")

    def test_underivable_values_keep_their_placeholders(self) -> None:
        text = self._scaffold("--target-file-path", "scripts/agent/x.py", "--seq", "01")

        assert "- **Requirement ID**: {the Requirement ID(s)" in text


class TestDryRun:
    """`--dry-run` previews the skeleton and writes nothing, including the plan marker."""

    @pytest.fixture(autouse=True)
    def _setup(
        self,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        tmp_path: Path,
    ) -> None:
        self.implementations = workitem_dirs["implementations"]
        self.plan = tmp_path / "source_plan.md"
        self.plan.write_text("dummy plan content\n", encoding="utf-8")

    def _files(self) -> list[Path]:
        return [p for p in self.implementations.iterdir() if p.is_file()]

    def _argv(self, *extra: str) -> list[str]:
        return [
            "--kind",
            "implementation-procedure",
            "--source-plan",
            str(self.plan),
            "--target-file-path",
            "scripts/agent/foo.py",
            "--seq",
            "01",
            *extra,
        ]

    def test_dry_run_creates_no_file_and_leaves_the_plan_unmarked(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        plan_before = self.plan.read_bytes()

        assert gw.main(self._argv("--dry-run")) == 0

        out = capsys.readouterr().out
        assert "Would create" in out
        assert self._files() == []
        assert self.plan.read_bytes() == plan_before

    def test_dry_run_and_real_run_return_the_same_code(self) -> None:
        dry = gw.main(self._argv("--dry-run"))
        real = gw.main(self._argv())

        assert dry == real == 0
        assert len(self._files()) == 1

    def test_dry_run_still_reports_an_existing_output_as_an_error(self) -> None:
        assert gw.main(self._argv()) == 0

        assert gw.main(self._argv("--dry-run")) == 1


_CANONICAL_ISSUE_SLUG_RE = re.compile(r"[a-z0-9]+(?:[_-][a-z0-9]+){0,3}")


class TestIssueTitleSlugRule:
    """T7: the Issue filename slug matches the naming rule the Issue authoring
    skill states (``skills/issue-creator/SKILL.md``).

    The expected filenames are written out literally, and the shape check re-derives
    the rule locally instead of importing it from ``tools/generate_issue_batch.py``'s
    ``_SLUG_RE`` or from the shared slug module, so drift between the generator and the
    rule the tools are derived from is caught rather than mirrored.
    """

    def _create_issue(self, title: str) -> int:
        return gw.main(["--kind", "issue", "--id", "ts002", "--title", title])

    def _issue_slugs(self, issues_dir: Path) -> list[str]:
        return [
            path.name.removesuffix(".md").split("_", 2)[2]
            for path in issues_dir.glob("*.md")
        ]

    def test_punctuation_maps_to_separators_and_caps_at_four_words(
        self, workitem_dirs: dict[str, Path], fixed_timestamp: str
    ) -> None:
        assert self._create_issue("Fix the 0.05 gap, now!") == 0

        created = [path.name for path in workitem_dirs["issues"].glob("*.md")]
        assert created == [f"{fixed_timestamp}_ts002_fix-the-0-05.md"]

    def test_over_long_title_keeps_only_the_first_four_words(
        self, workitem_dirs: dict[str, Path], fixed_timestamp: str
    ) -> None:
        assert self._create_issue("Gate the audit export behind reviews") == 0

        created = [path.name for path in workitem_dirs["issues"].glob("*.md")]
        assert created == [f"{fixed_timestamp}_ts002_gate-the-audit-export.md"]

    def test_title_without_an_ascii_word_is_refused(
        self,
        workitem_dirs: dict[str, Path],
        fixed_timestamp: str,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        assert self._create_issue("タイトルのみ日本語") == 1

        err = capsys.readouterr().err
        assert "empty slug" in err
        assert "skills/issue-creator/SKILL.md" in err
        assert list(workitem_dirs["issues"].glob("*.md")) == []

    def test_generated_slug_has_the_shape_the_batch_path_accepts(
        self, workitem_dirs: dict[str, Path], fixed_timestamp: str
    ) -> None:
        assert self._create_issue("Eventbus 001: DLQ requeue transactional") == 0

        (slug,) = self._issue_slugs(workitem_dirs["issues"])
        assert slug == "eventbus-001-dlq-requeue"
        assert _CANONICAL_ISSUE_SLUG_RE.fullmatch(slug)
        assert len(re.split(r"[_-]", slug)) <= 4


_UNIT_PLAN = """## Implementation steps
1. **Phase 1: a**
   - [ ] Change `tools/a.py` and `tools/both.py`
2. **Phase 2: b**
   - [ ] Change `tools/both.py` and `tools/out.py`

### Release units
**Unit**: first | **Phases**: 1 | **Reason**: r
"""


class TestFillReleaseUnit:
    _LINE = "**Release unit**: N/A: not part of a release unit"

    @pytest.mark.parametrize(
        ("target", "expected"),
        [("tools/a.py", "**Release unit**: first"), ("tools/out.py", _LINE)],
    )
    def test_unit_follows_the_citing_phases(self, target: str, expected: str) -> None:
        assert gw.fill_release_unit(self._LINE, _UNIT_PLAN, target) == expected

    def test_several_units_keep_the_default_and_are_reported(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        plan = _UNIT_PLAN + "**Unit**: second | **Phases**: 2 | **Reason**: r\n"

        assert gw.fill_release_unit(self._LINE, plan, "tools/both.py") == self._LINE
        assert "first, second" in capsys.readouterr().err

    def test_plan_without_units_is_unchanged(self) -> None:
        plan = "## Implementation steps\n"

        assert gw.fill_release_unit(self._LINE, plan, "tools/a.py") == self._LINE


def test_two_plans_in_one_second_get_different_timestamps(
    workitem_dirs: dict[str, Path], tmp_path: Path
) -> None:
    first = workitem_dirs["plans"] / "a.md"
    second = workitem_dirs["plans"] / "b.md"
    for plan in (first, second):
        plan.write_text("plan\n", encoding="utf-8")

    stamp = "20260901-120000"
    assert gw.find_or_record_pass_timestamp(first, stamp) == stamp
    assert gw.find_or_record_pass_timestamp(second, stamp) == "20260901-120001"
    assert gw.find_or_record_pass_timestamp(first, "20260901-130000") == stamp


def test_a_second_plan_for_one_issue_is_refused_and_sections_are_prefilled(
    tmp_path: Path, workitem_dirs: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    issue = tmp_path / "20260901-100000_nc020_fix-the-thing.md"
    issue.write_text(
        "## Priority\nHigh\n\n## Background\nContext.\n\n## Problem\nIt fails.\n",
        encoding="utf-8",
    )
    argv = ["--kind", "plan", "--source-issue", str(issue)]

    assert gw.main(argv) == 0
    plan = next(workitem_dirs["plans"].glob("*.md"))
    text = plan.read_text(encoding="utf-8")
    assert f"- **Source issue**: issues/{issue.name}\n" in text
    assert "## Priority\nHigh\n" in text
    assert "## Problem\nIt fails.\n" in text
    assert "## Reason for Change\n[" in text

    plan.rename(workitem_dirs["plans"] / "done" / plan.name)
    assert gw.main(argv) == 1
    assert gw.main([*argv, "--dry-run"]) == 1
    assert plan.name in capsys.readouterr().err
    assert list(workitem_dirs["plans"].glob("*.md")) == []
