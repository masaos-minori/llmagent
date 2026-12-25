"""Tests for tools/check_import_cycles.py.

Pins the clean run, the seeded cycle, the four scan semantics the checker
docstring states, the two relative-import forms and their mis-resolution
(characterization, `issues/20261225-124541_impcyc001_check-import-cycles-relative.md`),
and one live-tree run marked `repo_scan`. Every fixture case patches the module
global `SCRIPTS` (`tools/check_import_cycles.py:33`) so no case reads the
repository tree.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools import check_import_cycles as ci

CYCLE_RE = re.compile(r"^cycle component: \['agent\.a', 'agent\.b'\]$")
SUMMARY_RE = re.compile(r"^0 multi-node cycles among (\d+) agent\.\* modules$")


def _scripts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, files: dict[str, str]
) -> Path:
    """Write `files` under a temporary `scripts/` root and patch `SCRIPTS` onto it."""
    root = tmp_path / "scripts"
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(ci, "SCRIPTS", root)
    return root


def test_clean_tree_exits_zero_with_the_summary_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _scripts(
        tmp_path,
        monkeypatch,
        {"agent/__init__.py": "", "agent/thing.py": "import json\n"},
    )
    assert ci.main() == 0
    assert capsys.readouterr().out == "0 multi-node cycles among 0 agent.* modules\n"


def test_seeded_two_node_cycle_is_reported_with_exit_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _scripts(
        tmp_path,
        monkeypatch,
        {"agent/a.py": "import agent.b\n", "agent/b.py": "import agent.a\n"},
    )
    assert ci.main() == 1
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 1
    assert CYCLE_RE.match(out[0])


def test_function_and_class_body_imports_produce_no_edge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # If either body import counted, the one-way edge agent.b -> agent.a would
    # close into a cycle and exit 1; the pin sees the one-way edge instead.
    _scripts(
        tmp_path,
        monkeypatch,
        {
            "agent/a.py": "def f():\n    import agent.b\n\n\nclass C:\n    import agent.b\n",
            "agent/b.py": "import agent.a\n",
        },
    )
    assert ci.main() == 0
    assert capsys.readouterr().out == "0 multi-node cycles among 2 agent.* modules\n"


def test_type_checking_bodies_are_excluded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # An unexcluded TYPE_CHECKING edge would close the cycle with agent.b ->
    # agent.a and exit 1.
    _scripts(
        tmp_path,
        monkeypatch,
        {
            "agent/a.py": (
                "from typing import TYPE_CHECKING\n\n"
                "if TYPE_CHECKING:\n    import agent.b\n"
            ),
            "agent/b.py": "import agent.a\n",
        },
    )
    assert ci.main() == 0
    assert capsys.readouterr().out == "0 multi-node cycles among 2 agent.* modules\n"


def test_try_and_plain_if_bodies_are_scanned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Unscanned bodies would leave the gated edges empty and print the summary.
    _scripts(
        tmp_path,
        monkeypatch,
        {
            "agent/a.py": (
                "try:\n    import agent.b\nexcept ImportError:\n    pass\n"
                "if True:\n    import agent.c\n"
            ),
            "agent/b.py": "import agent.a\n",
            "agent/c.py": "import agent.a\n",
        },
    )
    assert ci.main() == 1
    out = capsys.readouterr().out.splitlines()
    assert out == ["cycle component: ['agent.a', 'agent.b', 'agent.c']"]


def test_package_composition_edge_is_reported_as_info_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _scripts(
        tmp_path,
        monkeypatch,
        {"agent/__init__.py": "import agent.sub\n", "agent/sub.py": "import agent\n"},
    )
    assert ci.main() == 0
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "info: pre-existing package-internal cycle (composition edges): "
        "['agent', 'agent.sub']",
        "0 multi-node cycles among 2 agent.* modules",
    ]


@pytest.mark.characterization
def test_from_sibling_import_form_resolves_and_reports_the_cycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The `from .b import y` form resolves to the sibling and its cycle is
    reported — the documented behavior at `tools/check_import_cycles.py:12`
    holds for this form only. Follow-up:
    `issues/20261225-124541_impcyc001_check-import-cycles-relative.md`.
    """
    _scripts(
        tmp_path,
        monkeypatch,
        {
            "agent/pkg/a.py": "from .b import y\n",
            "agent/pkg/b.py": "from .a import x\n",
        },
    )
    assert ci.main() == 1
    out = capsys.readouterr().out.splitlines()
    assert out == ["cycle component: ['agent.pkg.a', 'agent.pkg.b']"]


@pytest.mark.characterization
def test_from_package_import_form_resolves_to_the_package_and_hides_the_cycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The `from . import b` form carries `module=None`, so `resolve_target`
    (`tools/check_import_cycles.py:70-78`) returns the containing package
    `agent.pkg` instead of the sibling: the edges `agent.pkg.a -> agent.pkg`
    and `agent.pkg.b -> agent.pkg` hide a package-internal cycle and the run
    exits 0. Follow-up:
    `issues/20261225-124541_impcyc001_check-import-cycles-relative.md`.
    """
    _scripts(
        tmp_path,
        monkeypatch,
        {"agent/pkg/a.py": "from . import b\n", "agent/pkg/b.py": "from . import a\n"},
    )
    assert ci.main() == 0
    assert capsys.readouterr().out == "0 multi-node cycles among 3 agent.* modules\n"


@pytest.mark.characterization
def test_package_init_relative_import_resolves_one_level_too_high(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`from . import a` in `agent/pkg/__init__.py` names the referent
    `agent.pkg.a`, but `resolve_target` resolves it to the parent package
    `agent` (the `module.endswith("__init__")` branch at
    `tools/check_import_cycles.py:73` is unreachable because `module_name`
    strips `__init__.py`). The mis-resolved edge `agent.pkg -> agent` pairs
    with the composition edge `agent -> agent.pkg` into a cycle the gated scan
    cannot report, so the printed cycle names the parent package, not the
    submodule, and appears only as the info line. Follow-up:
    `issues/20261225-124541_impcyc001_check-import-cycles-relative.md`.
    """
    _scripts(
        tmp_path,
        monkeypatch,
        {
            "agent/__init__.py": "import agent.pkg\n",
            "agent/pkg/__init__.py": "from . import a\n",
            "agent/pkg/a.py": "",
        },
    )
    assert ci.main() == 0
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "info: pre-existing package-internal cycle (composition edges): "
        "['agent', 'agent.pkg']",
        "0 multi-node cycles among 2 agent.* modules",
    ]


@pytest.mark.repo_scan
def test_live_repository_scan_reports_no_multi_node_cycle(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert ci.main() == 0
    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    summaries = [line for line in lines if SUMMARY_RE.match(line)]
    assert len(summaries) == 1
    matched = SUMMARY_RE.match(summaries[0])
    assert matched is not None
    assert int(matched.group(1)) > 0
    for line in lines:
        assert line == summaries[0] or line.startswith("info:")
