"""tests/tools/test_render_template.py
Unit tests for tools/render_template.py over a fixture template and records file.

The tool renders placeholder text only, so these tests check the naming convention,
the per-record placeholder values, the dry-run guarantee, and the exit codes.
"""

from __future__ import annotations

import json
from pathlib import Path

import tools.render_template as rt

TEMPLATE = """## Goal

`{path}` renders as {name} at row {seq} with add_import {add_import}.

## Implementation
### Target file
`{path}`
"""


def _records_file(tmp_path: Path, records: list[dict[str, object]]) -> Path:
    path = tmp_path / "records.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_renders_one_document_per_record_with_the_naming_convention(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template.md"
    template.write_text(TEMPLATE, encoding="utf-8")
    records = _records_file(
        tmp_path,
        [
            {
                "path": "tests/mcp_servers/mdq/test_a.py",
                "name": "test_a.py",
                "seq": 48,
                "add_import": True,
            }
        ],
    )
    out = tmp_path / "out"
    assert (
        rt.main(
            [
                "--template",
                str(template),
                "--records",
                str(records),
                "--output-dir",
                str(out),
            ]
        )
        == 0
    )
    # The dots of the target path are kept, as `generate_workitem.py` names them.
    written = out / "20261128-095153_48_tests_mcp_servers_mdq_test_a.py.md"
    assert written.is_file()
    text = written.read_text(encoding="utf-8")
    assert (
        "`tests/mcp_servers/mdq/test_a.py` renders as test_a.py at row 48 with add_import True."
        in text
    )
    assert "{" not in text


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    template = tmp_path / "template.md"
    template.write_text(TEMPLATE, encoding="utf-8")
    records = _records_file(
        tmp_path,
        [
            {
                "path": "tests/demo/test_b.py",
                "name": "test_b.py",
                "seq": 49,
                "add_import": False,
            }
        ],
    )
    out = tmp_path / "out"
    assert (
        rt.main(
            [
                "--template",
                str(template),
                "--records",
                str(records),
                "--output-dir",
                str(out),
                "--dry-run",
            ]
        )
        == 0
    )
    assert not out.exists()


def test_record_missing_a_placeholder_the_template_uses_is_refused(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template.md"
    template.write_text(TEMPLATE, encoding="utf-8")
    records = _records_file(
        tmp_path,
        [
            {
                "path": "tests/demo/test_c.py",
                "name": "test_c.py",
                "seq": 50,
                "add_import": False,
            },
            {
                "path": "tests/demo/test_d.py",
                "name": "test_d.py",
                "seq": 51,
            },
        ],
    )
    out = tmp_path / "out"
    assert (
        rt.main(
            [
                "--template",
                str(template),
                "--records",
                str(records),
                "--output-dir",
                str(out),
            ]
        )
        == 1
    )
    # The sound record is still written: a refusal is reported per record.
    assert (out / "20261128-095153_50_tests_demo_test_c.py.md").is_file()
    assert not (out / "20261128-095153_51_tests_demo_test_d.py.md").exists()


def test_unreadable_or_empty_input_is_a_usage_error(tmp_path: Path) -> None:
    template = tmp_path / "template.md"
    template.write_text(TEMPLATE, encoding="utf-8")
    assert (
        rt.main(
            [
                "--template",
                str(template),
                "--records",
                str(tmp_path / "absent.json"),
                "--output-dir",
                str(tmp_path / "out"),
            ]
        )
        == 2
    )
    records = _records_file(tmp_path, [])
    assert (
        rt.main(
            [
                "--template",
                str(template),
                "--records",
                str(records),
                "--output-dir",
                str(tmp_path / "out"),
            ]
        )
        == 2
    )
