"""tests/tools/test_scan_blast_radius.py
Unit tests for tools/scan_blast_radius.py on a temporary repository tree.

Requirement citation: issues/done/20261127-085933_amem005_episodic-retention-policy.md
(planning aid required by `issue-to-plan` Step 3 for the `Affected areas` Blast Radius column).
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.scan_blast_radius as sbr


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _tree(root: Path) -> Path:
    _write(root, "scripts/db/maintenance.py", "def prune() -> int:\n    return 0\n")
    _write(
        root,
        "scripts/agent/services/runner.py",
        "from db.maintenance import prune\n",
    )
    _write(
        root,
        "scripts/agent/services/other.py",
        "import db.maintenance\nprint(db.maintenance)\n",
    )
    _write(
        root,
        "tests/db/test_maintenance.py",
        "from tools.x import y\nfrom db.maintenance import prune\n",
    )
    _write(root, "scripts/db/other.py", "from db import maintenance\n")
    return root


def test_import_path_resolves_the_dotted_name() -> None:
    assert sbr.import_path(Path("scripts/db/maintenance.py")) == "db.maintenance"
    assert sbr.import_path(Path("scripts/db/__init__.py")) == "db"


def test_import_path_is_empty_outside_scripts() -> None:
    assert sbr.import_path(Path("tools/scan_blast_radius.py")) == ""
    assert sbr.import_path(Path("scripts/notes.md")) == ""


def test_matches_import_covers_direct_submodule_and_from_names() -> None:
    assert sbr.matches_import("db.maintenance", None, "db.maintenance")
    assert sbr.matches_import("db.maintenance.helpers", None, "db.maintenance")
    assert sbr.matches_import("db", "maintenance, other", "db.maintenance")
    assert sbr.matches_import("db", "maintenance as m", "db.maintenance")
    assert not sbr.matches_import("db", "other", "db.maintenance")
    assert not sbr.matches_import("shared.db", None, "db.maintenance")


def test_count_importers_counts_each_file_once_and_skips_the_target(
    tmp_path: Path,
) -> None:
    root = _tree(tmp_path)
    scripts, tests, importers = sbr.count_importers(
        "db.maintenance", Path("scripts/db/maintenance.py"), root
    )
    assert scripts == 3
    assert tests == 1
    assert importers == [
        "scripts/agent/services/other.py",
        "scripts/agent/services/runner.py",
        "scripts/db/other.py",
        "tests/db/test_maintenance.py",
    ]


def test_main_prints_counts_and_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    root = _tree(tmp_path)
    assert sbr.main(["scripts/db/maintenance.py"], root) == 0
    out = capsys.readouterr().out
    assert "scripts/db/maintenance.py (db.maintenance): scripts=3 tests=1" in out
    assert "   tests/db/test_maintenance.py" in out


def test_main_exits_two_for_an_unresolvable_target(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    root = _tree(tmp_path)
    assert sbr.main(["scripts/db/maintenance.py", "docs/plan.md"], root) == 2
    err = capsys.readouterr().err
    assert "cannot resolve import path for docs/plan.md" in err
