"""tests/tools/test_scan_reexport_usage.py
Unit tests for tools/scan_reexport_usage.py on a temporary repository tree.

Requirement citation: issues/done/20261204-102137_shared004_dedup-safety-api-removal.md
(planning aid required by `issue-to-plan` Step 3 to confirm that a facade name has no consumer
outside its owning family before it is recorded as a removal candidate).
"""

from __future__ import annotations

from pathlib import Path

import tools.scan_reexport_usage as sru

FACADE = '''"""Docstring that names ALPHA only in prose."""

from shared.member import ALPHA, BETA, PRIVATE

__all__ = [
    "ALPHA",
    "BETA",
    "KEPT",
]

KEPT = 1

def use() -> int:
    return KEPT
'''

FAMILY = "ALPHA = 1\nBETA = 2\nPRIVATE = 3\n"
CONSUMER = "from shared.mcp_facade import BETA\nprint(BETA)\n"
TOOL = "from shared.mcp_facade import PRIVATE\n"
TEST = "from shared.mcp_facade import BETA\nassert BETA == 2\n"


def _tree(root: Path) -> Path:
    for rel, text in (
        ("scripts/shared/mcp_facade.py", FACADE),
        ("scripts/shared/member.py", FAMILY),
        ("scripts/agent/consumer.py", CONSUMER),
        ("tools/check_gate.py", TOOL),
        ("tests/shared/test_consumer.py", TEST),
    ):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def _rows(
    root: Path, exclude: set[Path], include_imported: bool = False
) -> dict[str, sru.Row]:
    facade = root / "scripts/shared/mcp_facade.py"
    return {
        row.name: row
        for row in sru.classify(
            facade, exclude, list(sru.DEFAULT_DIRS), root, include_imported
        )
    }


def test_reexport_only_name_has_no_consumer(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    row = _rows(root, {root / "scripts/shared/member.py"})["ALPHA"]
    assert row.status == "re-export-only"
    assert row.in_all
    assert row.imported
    assert row.body_uses == []
    assert row.total_consumers == 0


def test_docstring_prose_is_not_a_body_use(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    # ALPHA appears in the module docstring only, so prose does not make it body-used.
    assert (
        _rows(root, {root / "scripts/shared/member.py"})["ALPHA"].status
        == "re-export-only"
    )


def test_consumer_outside_the_family_is_counted_per_directory(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    row = _rows(root, {root / "scripts/shared/member.py"})["BETA"]
    assert sorted(row.consumers) == ["scripts", "tests"]
    assert row.total_consumers == 4


def test_family_member_is_not_a_consumer(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    row = _rows(root, {root / "scripts/shared/member.py"})["BETA"]
    hits = [hit for hits in row.consumers.values() for hit in hits]
    assert not any("shared/member.py" in hit for hit in hits)
    assert not any("mcp_facade.py" in hit for hit in hits)


def test_locally_defined_name_is_body_used(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    row = _rows(root, set())["KEPT"]
    assert row.status == "body-used"
    assert row.in_all
    assert not row.imported
    assert len(row.body_uses) == 2


def test_imported_names_are_skipped_unless_requested(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    exclude = {root / "scripts/shared/member.py"}
    assert "PRIVATE" not in _rows(root, exclude)
    row = _rows(root, exclude, include_imported=True)["PRIVATE"]
    assert not row.in_all
    assert row.status == "re-export-only"
    assert row.total_consumers == 1
    assert row.consumers == {"tools": ["tools/check_gate.py:1"]}


def test_missing_facade_returns_usage_exit_code(tmp_path: Path) -> None:
    assert (
        sru.main(["--facade", str(tmp_path / "absent.py"), "--root", str(tmp_path)])
        == 2
    )
