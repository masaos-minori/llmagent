"""tests/tools/test_legacy_memory_surface_inventory.py

Inventory fence for the legacy Agent memory surface that ADR-008 INV-20 to INV-22 retire
(plan 20261128-223708_adrr010_agent-memory-schema, REQ-003). The surface is still
implemented: the Session DDL keeps the `semantic` memory type and the `pinned` column,
`scripts/agent/memory/` keeps the JSONL store and pin operations, `config/agent.toml`
keeps `memory_jsonl_dir`, `memory_retention_days`, and `memory_max_pinned`, and the
`/memory` command is still registered. ADR-008 Decision Detail #27
(docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:143) blocks the destructive
removal, so this fence makes a partial or silent removal fail CI instead of passing it.
Retention and shape questions stay open in `SHARED-003`, `SHARED-004`, and `SHARED-005`
(docs/00_governance/governance_03_issue-and-uncertainty-management.md). Delete this file
in the same commit that removes the four layers it enumerates.

The four enumerations assert presence, not absence: they are not the Agent half of
ADR-008 INV-22 evidence, and `docs/10_adr/adr_01_index.md:223` stays `Not verified`
while the gate holds. The test reads repository text only and imports nothing from
`scripts/`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = ("scripts", "config", "deploy", "tools")
TEXT_SUFFIXES = {".py", ".toml", ".yaml", ".yml", ".sh", ".sql", ".json", ".txt"}
CACHE_DIRS = {"__pycache__", ".mypy_cache", ".grimp_cache"}

LEGACY_TOKENS = (
    "memory_jsonl_dir",
    "JsonlMemoryStore",
    "import_from_jsonl",
    "memory_links",
)

SESSION_MEMORY_DDL_ITEMS: tuple[str, ...] = (
    "CREATE TABLE IF NOT EXISTS memories",
    "CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts",
    "CREATE TABLE IF NOT EXISTS memory_links",
    "CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec",
    "memory_type IN ('semantic','episodic')",
    "pinned      INTEGER NOT NULL DEFAULT 0",
)
LEGACY_MEMORY_MODULES: tuple[str, ...] = (
    "jsonl_store.py",
    "import_ops.py",
    "pin_ops.py",
    "config_path.py",
    "rebuild_ops.py",
)
RETIRED_CONFIG_KEYS: tuple[str, ...] = (
    "memory_jsonl_dir",
    "memory_retention_days",
    "memory_max_pinned",
)
MEMORY_ROUTE_MARKERS: tuple[str, ...] = ('name="/memory"', 'handler="_cmd_memory"')
MEMORY_ROUTE_HANDLERS: tuple[str, ...] = (
    "cmd_memory.py",
    "memory_data_ops.py",
    "memory_rebuild_ops.py",
    "memory_status.py",
)
LEGACY_TOKEN_OWNERS: frozenset[str] = frozenset(
    {
        "config/agent.toml",
        "deploy/init_db.sh",
        "scripts/agent/commands/cmd_config_display.py",
        "scripts/agent/commands/memory_data_ops.py",
        "scripts/agent/commands/memory_rebuild_ops.py",
        "scripts/agent/config_dataclasses.py",
        "scripts/agent/config_section_builders.py",
        "scripts/agent/factory.py",
        "scripts/agent/memory/__init__.py",
        "scripts/agent/memory/config_path.py",
        "scripts/agent/memory/import_ops.py",
        "scripts/agent/memory/ingestion.py",
        "scripts/agent/memory/jsonl_store.py",
        "scripts/agent/memory/store.py",
        "scripts/agent/memory/write_ops.py",
        "scripts/db/schema_sql.py",
        "scripts/db/session_consistency.py",
        "scripts/db/store_impl.py",
        "tools/check_db_separation.py",
    }
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _text_files(root: Path) -> list[Path]:
    """Return every text file under the scan roots of `root`, excluding cache directories.

    A cache directory holds generated copies of scanned source text, so a hit there is a
    duplicate of an enumerated owner rather than a new one.
    """
    files: list[Path] = []
    for root_name in SCAN_ROOTS:
        base = root / root_name
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if any(cache in path.parts for cache in CACHE_DIRS):
                continue
            files.append(path)
    return files


def check_session_ddl_elements(schema_sql: Path) -> list[str]:
    """Return the expected Session DDL items present in the schema template text."""

    text = _read(schema_sql)
    return sorted(item for item in SESSION_MEMORY_DDL_ITEMS if item in text)


def check_legacy_memory_modules(memory_dir: Path) -> list[str]:
    """Return the legacy Agent memory modules present under `memory_dir`."""

    return sorted(
        name for name in LEGACY_MEMORY_MODULES if (memory_dir / name).is_file()
    )


def check_retired_config_keys(agent_toml: Path) -> list[str]:
    """Return the retired-by-policy configuration keys assigned in `agent_toml`."""

    text = _read(agent_toml)
    return sorted(key for key in RETIRED_CONFIG_KEYS if f"{key} =" in text)


def check_memory_route(commands_dir: Path) -> list[str]:
    """Return the `/memory` route markers in the command definitions and handlers."""

    found: list[str] = []
    defs = commands_dir / "command_defs_list.py"
    if defs.is_file():
        text = _read(defs)
        found.extend(marker for marker in MEMORY_ROUTE_MARKERS if marker in text)
    found.extend(
        name for name in MEMORY_ROUTE_HANDLERS if (commands_dir / name).is_file()
    )
    return sorted(found)


def find_legacy_token_owners(repo_root: Path) -> list[str]:
    """Return every `rel:line` under the scan roots carrying a legacy memory token."""

    hits: list[str] = []
    for path in _text_files(repo_root):
        text = _read(path)
        rel = path.relative_to(repo_root)
        for line_no, line in enumerate(text.splitlines(), start=1):
            if any(token in line for token in LEGACY_TOKENS):
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    return sorted(hits)


def _owner_paths(hits: list[str]) -> set[str]:
    return {hit.split(":", 1)[0] for hit in hits}


def test_session_ddl_elements_match_the_enumeration() -> None:
    """Every enumerated Session DDL element must still be declared."""

    found = check_session_ddl_elements(REPO_ROOT / "scripts/db/schema_sql.py")
    missing = sorted(set(SESSION_MEMORY_DDL_ITEMS) - set(found))
    assert not missing, "legacy Session memory DDL elements removed:\n" + "\n".join(
        missing
    )


def test_legacy_memory_modules_match_the_enumeration() -> None:
    """Every enumerated legacy Agent memory module must still exist."""

    found = check_legacy_memory_modules(REPO_ROOT / "scripts/agent/memory")
    missing = sorted(set(LEGACY_MEMORY_MODULES) - set(found))
    assert not missing, "legacy Agent memory modules removed:\n" + "\n".join(missing)


def test_retired_config_keys_match_the_enumeration() -> None:
    """Every retired-by-policy configuration key must still be assigned."""

    found = check_retired_config_keys(REPO_ROOT / "config/agent.toml")
    missing = sorted(set(RETIRED_CONFIG_KEYS) - set(found))
    assert not missing, "retired memory configuration keys removed:\n" + "\n".join(
        missing
    )


def test_memory_route_match_the_enumeration() -> None:
    """The `/memory` route and its handler modules must still be registered."""

    found = check_memory_route(REPO_ROOT / "scripts/agent/commands")
    expected = set(MEMORY_ROUTE_MARKERS) | set(MEMORY_ROUTE_HANDLERS)
    missing = sorted(expected - set(found))
    assert not missing, "the /memory route lost a marker or handler:\n" + "\n".join(
        missing
    )


@pytest.mark.repo_scan
def test_legacy_token_owners_match_the_enumeration() -> None:
    """No file outside the enumerated owners may carry a legacy memory token."""

    hits = find_legacy_token_owners(REPO_ROOT)
    offenders = sorted(_owner_paths(hits) - LEGACY_TOKEN_OWNERS)
    assert not offenders, "legacy memory tokens outside the inventory:\n" + "\n".join(
        hit for hit in hits if hit.split(":", 1)[0] in offenders
    )


def test_ddl_fixture_fails_when_the_semantic_alternative_is_removed(
    tmp_path: Path,
) -> None:
    """The DDL enumeration fails when the `semantic` alternative is dropped."""

    scratch = tmp_path / "schema_sql.py"
    text = _read(REPO_ROOT / "scripts/db/schema_sql.py")
    scratch.write_text(
        text.replace("memory_type IN ('semantic','episodic')", ""), encoding="utf-8"
    )
    found = check_session_ddl_elements(scratch)
    assert "memory_type IN ('semantic','episodic')" not in found
    assert sorted(set(SESSION_MEMORY_DDL_ITEMS) - set(found)) == [
        "memory_type IN ('semantic','episodic')"
    ]


def test_module_fixture_fails_when_a_legacy_module_is_missing(tmp_path: Path) -> None:
    """The module enumeration fails when `pin_ops.py` is removed."""

    scratch = tmp_path / "memory"
    scratch.mkdir()
    for name in LEGACY_MEMORY_MODULES:
        if name == "pin_ops.py":
            continue
        (scratch / name).write_text("# scratch copy\n", encoding="utf-8")
    found = check_legacy_memory_modules(scratch)
    assert "pin_ops.py" not in found
    assert sorted(set(LEGACY_MEMORY_MODULES) - set(found)) == ["pin_ops.py"]


def test_config_fixture_fails_when_a_retired_key_is_missing(tmp_path: Path) -> None:
    """The configuration enumeration fails when `memory_max_pinned` is dropped."""

    scratch = tmp_path / "agent.toml"
    lines = _read(REPO_ROOT / "config/agent.toml").splitlines()
    scratch.write_text(
        "\n".join(line for line in lines if not line.startswith("memory_max_pinned")),
        encoding="utf-8",
    )
    found = check_retired_config_keys(scratch)
    assert "memory_max_pinned" not in found
    assert sorted(set(RETIRED_CONFIG_KEYS) - set(found)) == ["memory_max_pinned"]


def test_route_fixture_fails_when_the_memory_command_is_renamed(tmp_path: Path) -> None:
    """The route enumeration fails when the `/memory` CommandDef name is renamed."""

    scratch = tmp_path / "commands"
    scratch.mkdir()
    for name in MEMORY_ROUTE_HANDLERS:
        (scratch / name).write_text("# scratch copy\n", encoding="utf-8")
    text = _read(REPO_ROOT / "scripts/agent/commands/command_defs_list.py")
    (scratch / "command_defs_list.py").write_text(
        text.replace('name="/memory"', 'name="/mem"'), encoding="utf-8"
    )
    found = check_memory_route(scratch)
    assert 'name="/memory"' not in found
    missing = sorted(
        (set(MEMORY_ROUTE_MARKERS) | set(MEMORY_ROUTE_HANDLERS)) - set(found)
    )
    assert missing == ['name="/memory"']


def test_fence_fixture_fails_when_an_owner_is_added(tmp_path: Path) -> None:
    """The fence reports an out-of-inventory owner introduced under a scan root."""

    scratch = tmp_path / "scripts/agent/memory"
    scratch.mkdir(parents=True)
    (scratch / "extra_jsonl.py").write_text(
        "class JsonlMemoryStore:  # scratch fixture\n", encoding="utf-8"
    )
    owners = _owner_paths(find_legacy_token_owners(tmp_path))
    assert owners == {"scripts/agent/memory/extra_jsonl.py"}
    assert owners - LEGACY_TOKEN_OWNERS == {"scripts/agent/memory/extra_jsonl.py"}
