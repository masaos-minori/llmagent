"""tests/mcp_servers/test_config_isolation_import.py — Each MCP server reads only its own config file."""

from __future__ import annotations

import importlib
import json
import os
import re
import subprocess  # nosec B404 — fresh-interpreter import checks use a fixed argv
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

import pytest

from tests.mcp_servers._server_inventory import config_key, discovered_servers

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPTS = _ROOT / "scripts"

# Fresh interpreters bypass the conftest shutil.which shim; give them a stub firejail.
pytestmark = pytest.mark.usefixtures("firejail_on_path")

_SERVERS = [(meta.module, meta.own_config_file) for meta in discovered_servers()]
_TOKEN_VARS = [
    "MCP_SHELL_AUTH_TOKEN",
    "MCP_GIT_AUTH_TOKEN",
    "MCP_WEB_SEARCH_AUTH_TOKEN",
    "MCP_FILE_DELETE_AUTH_TOKEN",
    "MCP_FILE_WRITE_AUTH_TOKEN",
    "MCP_FILE_READ_AUTH_TOKEN",
    "MCP_GITHUB_AUTH_TOKEN",
    "MCP_CICD_AUTH_TOKEN",
    "MCP_RAG_PIPELINE_AUTH_TOKEN",
    "MCP_MDQ_AUTH_TOKEN",
]

_RECORD_SCRIPT = """
import json, sys
from shared.config_loader import ConfigLoader
loaded = []
original = ConfigLoader.load
def record(self, name, *args, **kwargs):
    loaded.append(name)
    return original(self, name, *args, **kwargs)
ConfigLoader.load = record
{prelude}
{body}
print(json.dumps({{"loaded": sorted(set(loaded)), "modules": sorted(m for m in sys.modules if m.startswith("mcp_servers.file."))}}))
"""


def _run(
    script: str,
    log_dir: Path,
    build_env: Callable[..., dict[str, str]],
    args: Sequence[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = build_env(
        {
            **{var: "test-token" for var in _TOKEN_VARS},
            "PYTHONPATH": str(_SCRIPTS),
            "LLMAGENT_LOG_DIR": str(log_dir),
        }
    )
    cmd = [sys.executable, "-c", script]
    if args:
        cmd += args
    return subprocess.run(  # nosec B603 — fixed argv, no shell
        cmd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


# Fresh-interpreter record script for the single-execution regression. It runs the
# real run_http() (only uvicorn.Config is stubbed) and counts how many times the
# target module is imported under its real name AFTER runpy executes ENTRY as
# __main__. Any such re-import re-runs the module body, so this counts second
# executions precisely — independent of how many config-load sites the target has
# internally. The posture gate is forced to pass so run_http() proceeds to the
# uvicorn.Config stub.
_ONCE_RECORD = """
import importlib, json, runpy, sys
from types import SimpleNamespace
ENTRY = sys.argv[1]
TARGET = sys.argv[2]
_second = []
_orig_import_module = importlib.import_module
def counting_import(name, *a, **k):
    result = _orig_import_module(name, *a, **k)
    if name == TARGET:
        _second.append(result)
    return result
importlib.import_module = counting_import
from shared.config_loader import ConfigLoader
_loaded = []
_orig_load = ConfigLoader.load
def rec_load(self, name, *a, **k):
    _loaded.append(name)
    return _orig_load(self, name, *a, **k)
ConfigLoader.load = rec_load
import shared.security.startup_flow as flow
flow.run_startup_validation = lambda *a, **k: SimpleNamespace(validated=True, checks=[])
class _Reached(Exception):
    pass
_REACHED = False
def _stub_config(*a, **k):
    global _REACHED
    _REACHED = True
    raise _Reached
import uvicorn
uvicorn.Config = _stub_config
try:
    runpy.run_module(ENTRY, run_name="__main__", alter_sys=True)
except _Reached:
    pass
except SystemExit:
    pass
print(json.dumps({"entry": ENTRY, "target": TARGET, "second_imports": len(_second), "config_loads": sorted(set(_loaded)), "reached_startup": _REACHED}))
"""

# (entry, target, config_file): ENTRY is passed to runpy as __main__; TARGET is the
# module whose real-name re-import signals a second body execution. For the mdq
# entry point the entry module is mcp_servers.mdq (__main__.py) and the gated
# module is its mdq_server submodule.
# The mdq entry point is the package (`__main__.py`); its gated module is the submodule.
_ENTRY_OVERRIDES = {"mcp_servers.mdq.mdq_server": "mcp_servers.mdq"}
_ONCE_SERVERS: list[tuple[str, str, str]] = [
    (
        _ENTRY_OVERRIDES.get(meta.module, meta.module),
        meta.module,
        meta.own_config_file,
    )
    for meta in discovered_servers()
]


def _record(
    prelude: str,
    body: str,
    log_dir: Path,
    build_env: Callable[..., dict[str, str]],
) -> dict[str, list[str]]:
    result = _run(
        _RECORD_SCRIPT.format(prelude=prelude, body=body),
        log_dir,
        build_env=build_env,
    )
    assert result.returncode == 0, result.stderr
    parsed: dict[str, list[str]] = json.loads(result.stdout.strip().splitlines()[-1])
    return parsed


@pytest.mark.parametrize(("module", "config_file"), _SERVERS)
def test_restrict_first_import_loads_only_the_own_config(
    module: str,
    config_file: str,
    tmp_path: Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> None:
    recorded = _record(
        f"ConfigLoader.restrict_to({config_file!r})",
        f"import {module}",
        tmp_path,
        isolated_subprocess_env,
    )
    assert recorded["loaded"] == [config_file]


def test_importing_one_file_server_does_not_import_its_siblings(
    tmp_path: Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> None:
    recorded = _record(
        "",
        "import mcp_servers.file.read_server",
        tmp_path,
        isolated_subprocess_env,
    )
    assert recorded["loaded"] == ["file_read_mcp_server.toml"]
    assert "mcp_servers.file.delete_server" not in recorded["modules"]
    assert "mcp_servers.file.write_server" not in recorded["modules"]


@pytest.mark.parametrize(
    ("package", "alias", "submodule"),
    [
        ("git", "server", "git_server"),
        ("cicd", "server", "cicd_server"),
        ("github", "server", "github_server"),
        ("mdq", "models", "mdq_models"),
        ("mdq", "tools", "mdq_tools"),
        ("rag_pipeline", "service", "rag_pipeline_service"),
        ("web_search", "models", "web_search_models"),
    ],
)
def test_lazy_aliases_resolve_to_the_submodules(
    package: str, alias: str, submodule: str
) -> None:
    pkg = importlib.import_module(f"mcp_servers.{package}")
    assert getattr(pkg, alias) is importlib.import_module(
        f"mcp_servers.{package}.{submodule}"
    )


def test_unknown_package_attribute_raises() -> None:
    pkg = importlib.import_module("mcp_servers.git")
    with pytest.raises(AttributeError):
        pkg.not_an_alias  # noqa: B018 — attribute access is the behavior under test


@pytest.mark.parametrize(("entry", "target", "config_file"), _ONCE_SERVERS)
def test_a_server_module_executes_once_under_python_m(
    entry: str,
    target: str,
    config_file: str,
    tmp_path: Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> None:
    """Run the real run_http() (only uvicorn.Config stubbed) and assert the server
    module body executes exactly once under `python -m` / runpy.

    Measures the target module's real-name re-import count after runpy executes
    ENTRY as __main__: 0 means executed once, >=1 means the posture gate re-imported
    a second copy. Fails on current code (gate re-imports) and passes after the
    server.py fix (gate resolves the already-running instance). Also asserts only
    the server's own config file is loaded (REQ-001, REQ-004).
    """
    result = _run(
        _ONCE_RECORD,
        tmp_path,
        build_env=isolated_subprocess_env,
        args=[entry, target],
    )
    assert result.returncode == 0, result.stderr
    parsed = json.loads(result.stdout.strip().splitlines()[-1])
    assert parsed["second_imports"] == 0, (
        f"{entry} executed more than once under python -m "
        f"(re-imported {parsed['second_imports']} time(s))"
    )
    assert parsed["config_loads"] == [config_file]


@pytest.mark.parametrize(("entry", "target", "config_file"), _ONCE_SERVERS)
def test_a_server_starts_when_only_its_own_config_file_is_present(
    entry: str,
    target: str,
    config_file: str,
    tmp_path: Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> None:
    """ADR-002 INV-03: a server starts standalone when the config directory holds only
    its own file; no agent.toml and no sibling server config is available.

    The existing test_a_server_module_executes_once_under_python_m points the config
    directory at the repository's full config/ tree, so a cross-server read there can
    only fail as a permission error. Here nothing else exists in the directory, so any
    read of another file fails as an unavailable file, and reaching the stubbed
    uvicorn.Config shows the startup got past its own config read.
    """
    # Copy from the test-isolated config tree so the state paths in the file still
    # match the isolation environment the subprocess is given.
    source_config_dir = Path(os.environ["LLMAGENT_CONFIG_DIR"])
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    config_dir.joinpath(config_file).write_bytes(
        source_config_dir.joinpath(config_file).read_bytes()
    )

    def build_env(extra: Mapping[str, str] | None = None) -> dict[str, str]:
        env = isolated_subprocess_env(extra)
        env["LLMAGENT_CONFIG_DIR"] = str(config_dir)
        return env

    result = _run(_ONCE_RECORD, tmp_path, build_env=build_env, args=[entry, target])
    assert result.returncode == 0, result.stderr
    parsed = json.loads(result.stdout.strip().splitlines()[-1])
    assert parsed["reached_startup"] is True, (
        f"{entry} never reached its startup: {result.stderr}"
    )
    assert parsed["config_loads"] == [config_file], (
        f"{entry} read {parsed['config_loads']}; only {config_file} is present"
    )


def _entries() -> list[tuple[str, str, str]]:
    text = (_ROOT / "deploy" / "build_binaries.sh").read_text(encoding="utf-8")
    block = text[text.index("ENTRIES=(") : text.index("\n)\n", text.index("ENTRIES=("))]
    rows = re.findall(r'"([^"]+)"', block)
    parsed = []
    for row in rows:
        module, _name, cls, cfg = row.split(":")
        if cls:
            parsed.append((module, cls, cfg))
    return parsed


def test_token_vars_match_the_inventory() -> None:
    expected = {
        f"MCP_{config_key(meta).upper()}_AUTH_TOKEN" for meta in discovered_servers()
    }
    assert expected == set(_TOKEN_VARS)


def test_entries_table_matches_the_server_classes() -> None:
    entries = _entries()
    inventory = {
        (meta.module, meta.class_name, meta.own_config_file)
        for meta in discovered_servers()
    }
    assert set(entries) == inventory
    for module, class_name, config_file in entries:
        server_cls = getattr(importlib.import_module(module), class_name)
        assert server_cls.own_config_file == config_file


def test_launcher_template_restricts_config_before_the_server_import() -> None:
    text = (_ROOT / "deploy" / "build_binaries.sh").read_text(encoding="utf-8")
    restrict = text.index('ConfigLoader.restrict_to("${cfg}")')
    server_import = text.index("from ${module} import ${cls}")
    assert restrict < server_import


@pytest.mark.repo_scan
def test_mcp_servers_never_reference_the_removed_dedup_loader() -> None:
    """Pin the inject-only contract (mcpdl003 REQ-001/REQ-003, AC-002).

    Any reintroduction of config-discovery imports (or the removed symbols
    themselves) in `scripts/mcp_servers/` fails here: the dedup store is only
    ever configured by injection at bootstrap.
    """
    removed = ("load_dedup_config", "get_dedup_config", "clear_dedup_config_cache")
    offenders: list[str] = []
    for py in sorted((_SCRIPTS / "mcp_servers").rglob("*.py")):
        text = py.read_text(encoding="utf-8")
        for name in removed:
            if re.search(rf"\b{name}\b", text):
                offenders.append(f"{py.relative_to(_ROOT)}: {name}")
    assert not offenders, f"removed dedup loader referenced: {offenders}"

    import shared.mcp_dedup as facade

    for name in removed:
        assert not hasattr(facade, name), f"facade still exports {name}"


def _run_import_probe(
    statement: str,
    watched: str,
    tmp_path: Path,
    build_env: Callable[..., dict[str, str]],
    *,
    tokens: bool,
) -> bool:
    """Import `statement` in a fresh interpreter and report whether `watched` is loaded."""
    extra = {var: "test-token" for var in _TOKEN_VARS} if tokens else {}
    env = build_env(
        {
            **extra,
            "PYTHONPATH": str(_SCRIPTS),
            "LLMAGENT_LOG_DIR": str(tmp_path),
        }
    )
    script = f"import sys\n{statement}\nprint('LOADED' if {watched!r} in sys.modules else 'ABSENT')"
    result = subprocess.run(  # nosec B603 — fixed argv, no shell
        [sys.executable, "-c", script],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1] == "LOADED"


def test_github_models_import_needs_no_token_and_skips_the_server(
    tmp_path: Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> None:
    loaded = _run_import_probe(
        "import mcp_servers.github.github_models",
        "mcp_servers.github.github_server",
        tmp_path,
        isolated_subprocess_env,
        tokens=False,
    )
    assert loaded is False


@pytest.mark.parametrize(("entry", "target", "config_file"), _ONCE_SERVERS)
def test_importing_the_parent_package_does_not_import_the_server_module(
    entry: str,
    target: str,
    config_file: str,
    tmp_path: Path,
    isolated_subprocess_env: Callable[..., dict[str, str]],
) -> None:
    parent = target.rpartition(".")[0]
    loaded = _run_import_probe(
        f"import {parent}",
        target,
        tmp_path,
        isolated_subprocess_env,
        tokens=True,
    )
    assert loaded is False, f"importing {parent} loaded {target}"
