"""tests/tools/test_compute_procedure_test_counts.py
Tests for tools/compute_procedure_test_counts.py: the per-file test counts computed for the files a
procedure's `## Validation plan` names, read from a pytest JUnit XML.
"""

from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from tools import compute_procedure_test_counts as counts

TOOL = (
    Path(__file__).resolve().parent.parent.parent
    / "tools"
    / "compute_procedure_test_counts.py"
)

# A test file that exists in the repository, so the classname-to-path rule resolves against it.
KNOWN = "tests/tools/test_build_batch_close_records.py"


def _xml(tmp_path: Path, cases: list[tuple[str, str, str]]) -> Path:
    """A JUnit XML holding one testcase per (classname, test name, outcome) triple.

    The outcome is the XML element pytest writes for it: `failure`, `skipped`, or nothing for a pass.
    """
    suite = ET.SubElement(ET.Element("testsuites"), "testsuite", name="pytest")
    for classname, name, outcome in cases:
        case = ET.SubElement(suite, "testcase", classname=classname, name=name)
        if outcome != "passed":
            ET.SubElement(case, outcome, message=outcome)
    path = tmp_path / "run.xml"
    path.write_text(ET.tostring(suite, encoding="unicode"), encoding="utf-8")
    return path


def _procedure(tmp_path: Path, lines: list[str]) -> Path:
    path = tmp_path / "proc.md"
    path.write_text(
        "## Validation plan\n\n" + "\n".join(lines) + "\n\n## Completion criteria\n",
        encoding="utf-8",
    )
    return path


def test_counts_are_per_file_and_a_class_segment_is_not_part_of_the_path(
    tmp_path: Path,
) -> None:
    """The module part of the classname is the file; three cases in one file count as three."""
    xml = _xml(
        tmp_path,
        [
            (KNOWN.replace("/", "."), "test_one", "passed"),
            (KNOWN.replace("/", "."), "test_two", "failure"),
            (KNOWN.replace("/", "."), "test_three", "skipped"),
        ],
    )

    assert counts.file_counts([xml]) == {
        KNOWN: {
            "file": KNOWN,
            "passed": 1,
            "failed": 1,
            "skipped": 1,
            "ran": True,
        }
    }


def test_a_named_file_the_run_did_not_collect_is_reported_as_not_run(
    tmp_path: Path,
) -> None:
    xml = _xml(tmp_path, [(KNOWN.replace("/", "."), "test_one", "passed")])
    proc = _procedure(tmp_path, ["- `uv run pytest tests/agent/test_context.py -q`."])

    assert counts.file_counts([xml]).get("tests/agent/test_context.py") is None
    assert counts.named_files(proc) == ["tests/agent/test_context.py"]


def test_a_procedure_that_names_no_test_file_is_refused(tmp_path: Path) -> None:
    proc = _procedure(tmp_path, ["- Full validation per `rules/toolchain.md`."])

    assert counts.named_files(proc) == []


def test_cli_reports_the_counts_and_exits_nonzero_for_a_file_that_did_not_run(
    tmp_path: Path,
) -> None:
    xml = _xml(tmp_path, [(KNOWN.replace("/", "."), "test_one", "passed")])
    proc = _procedure(
        tmp_path,
        [
            f"- `{KNOWN}` runs.",
            "- `uv run pytest tests/agent/test_context.py -q`.",
        ],
    )

    result = subprocess.run(
        [sys.executable, str(TOOL), "--junit", str(xml), str(proc)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert lines[0] == f"{proc}: {KNOWN} 1 passed"
    assert lines[1] == f"{proc}: tests/agent/test_context.py not run"


def test_cli_json_output_carries_the_procedure_and_its_named_files(
    tmp_path: Path,
) -> None:
    xml = _xml(tmp_path, [(KNOWN.replace("/", "."), "test_one", "passed")])
    proc = _procedure(tmp_path, [f"- `{KNOWN}` runs."])

    result = subprocess.run(
        [sys.executable, str(TOOL), "--junit", str(xml), "--json", str(proc)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert json.loads(result.stdout) == [
        {
            "procedure": str(proc),
            "files": [
                {
                    "file": KNOWN,
                    "passed": 1,
                    "failed": 0,
                    "skipped": 0,
                    "ran": True,
                }
            ],
        }
    ]


def test_a_missing_junit_file_exits_two(tmp_path: Path) -> None:
    proc = _procedure(tmp_path, [f"- `{KNOWN}` runs."])

    result = subprocess.run(
        [sys.executable, str(TOOL), "--junit", str(tmp_path / "absent.xml"), str(proc)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
