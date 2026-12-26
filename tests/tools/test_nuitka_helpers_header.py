"""tests/tools/test_nuitka_helpers_header.py — the canonical helpers header tool and the ccache wrapper.

The onefile build scripts retired with the module cutover (binmod004); the pair
they wired together — `tools/generate_nuitka_helpers_header.py` and
`deploy/nuitka_ccache_wrapper.sh` — stays covered here pending the follow-up
keep-or-retire decision.
"""

from __future__ import annotations

import os
import subprocess
import types
from pathlib import Path

import pytest

from tools import generate_nuitka_helpers_header as gen

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
WRAPPER = REPO_ROOT / "deploy" / "nuitka_ccache_wrapper.sh"


def _executable(path: Path, body: str) -> Path:
    path.write_text(f"#!/bin/sh\n{body}\n")
    path.chmod(0o755)
    return path


# -- deploy/nuitka_ccache_wrapper.sh -------------------------------------------------


def _run_wrapper(
    tmp_path: Path, header_text: str | None, *, canon: str | None, exit_code: int = 0
) -> tuple[subprocess.CompletedProcess[str], str, str]:
    """Run the wrapper against a fake ccache; return the result, the header the fake
    ccache saw, and the arguments it received."""
    build_dir = tmp_path / "x.build"
    build_dir.mkdir()
    if header_text is not None:
        (build_dir / "__helpers.h").write_text(header_text)
    source = build_dir / "module.a.c"
    source.write_text("int a;\n")
    seen = tmp_path / "seen"
    fake = _executable(
        tmp_path / "fake_ccache",
        f'cat "{build_dir}/__helpers.h" > "{seen}.header" 2>/dev/null\n'
        f'echo "$@" > "{seen}.args"\nexit {exit_code}',
    )
    env = {"PATH": "/usr/bin:/bin", "NUITKA_REAL_CCACHE": str(fake)}
    if canon is not None:
        canon_file = tmp_path / "canon.h"
        canon_file.write_text(canon)
        env["NUITKA_CANON_HELPERS"] = str(canon_file)
    result = subprocess.run(
        [str(WRAPPER), "gcc", "-c", str(source), f"-I{build_dir}"],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    header = Path(f"{seen}.header")
    args = Path(f"{seen}.args")
    return (
        result,
        header.read_text() if header.exists() else "",
        args.read_text() if args.exists() else "",
    )


def test_wrapper_replaces_a_differing_header_before_delegating(tmp_path: Path) -> None:
    result, header_seen, args = _run_wrapper(tmp_path, "per-binary\n", canon="canon\n")
    assert result.returncode == 0
    assert header_seen == "canon\n"
    assert args.startswith("gcc -c ")
    assert not list((tmp_path / "x.build").glob("*.canon.*"))


def test_wrapper_passes_through_without_a_canonical_header(tmp_path: Path) -> None:
    result, header_seen, args = _run_wrapper(tmp_path, "per-binary\n", canon=None)
    assert result.returncode == 0
    assert header_seen == "per-binary\n"
    assert args.startswith("gcc -c ")


def test_wrapper_does_not_create_a_missing_header(tmp_path: Path) -> None:
    _, header_seen, _ = _run_wrapper(tmp_path, None, canon="canon\n")
    assert header_seen == ""
    assert not (tmp_path / "x.build" / "__helpers.h").exists()


def test_wrapper_propagates_the_ccache_exit_status(tmp_path: Path) -> None:
    result, _, _ = _run_wrapper(tmp_path, "h\n", canon="canon\n", exit_code=3)
    assert result.returncode == 3


# -- tools/generate_nuitka_helpers_header.py ----------------------------------------------


def _fake_call_codes() -> types.ModuleType:
    module = types.ModuleType("fake_call_codes")
    attributes: dict[str, object] = {
        "max_quick_call": 2,
        "template_header_guard": "G<\n%(header_body)s\n>%(header_guard_name)s",
        "getTemplateCodeDeclaredFunction": lambda code: f"extern {code};",
        "getQuickCallCode": lambda n, has_tuple_arg: f"call{n}t{int(has_tuple_arg)}",
        "getQuickMixedCallCode": lambda n, has_tuple_arg, has_dict_values: (
            f"mixed{n}t{int(has_tuple_arg)}d{int(has_dict_values)}"
        ),
        "getQuickMethodCallCode": lambda n: f"method{n}",
    }
    for name, value in attributes.items():
        setattr(module, name, value)
    return module


def test_build_header_declares_every_variant_above_the_quick_calls() -> None:
    header = gen.build_header(_fake_call_codes(), 4)
    body = header.split("\n")[1:-1]
    assert body == sorted(body)
    assert "extern call3t0;" in body
    assert "extern mixed4t1d1;" in body
    assert "extern method4;" in body
    assert not any(line.startswith("extern call2") for line in body)
    assert len(body) == 2 * (2 + 4 + 1)


def test_build_header_is_deterministic() -> None:
    codes = _fake_call_codes()
    assert gen.build_header(codes, 6) == gen.build_header(codes, 6)


def test_main_writes_the_header(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gen.importlib, "import_module", lambda _n: _fake_call_codes())
    out = tmp_path / "sub" / "h.h"
    assert gen.main(["--out", str(out), "--max-arity", "3"]) == gen.EXIT_OK
    assert "extern call3t0;" in out.read_text()


def test_main_reports_a_missing_nuitka(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(_name: str) -> types.ModuleType:
        raise ImportError("no nuitka")

    monkeypatch.setattr(gen.importlib, "import_module", boom)
    out = tmp_path / "h.h"
    assert gen.main(["--out", str(out)]) == gen.EXIT_FAIL
    assert "no nuitka" in capsys.readouterr().err
    assert not out.exists()


def test_wrapper_script_is_executable_and_parses() -> None:
    assert os.access(WRAPPER, os.X_OK)
    parsed = subprocess.run(
        ["bash", "-n", str(WRAPPER)], capture_output=True, text=True, check=False
    )
    assert parsed.returncode == 0, parsed.stderr
