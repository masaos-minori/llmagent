"""tests/tools/test_legacy_memory_surface_inventory.py

Inventory fence for the legacy Agent memory surface that ADR-008 INV-20 to INV-22
retire (plan 20261128-223708_adrr010_agent-memory-schema, REQ-003 and REQ-004). The
surface is still implemented: the Session DDL keeps the `semantic` memory type and the
`pinned` column, `scripts/agent/memory/` keeps the JSONL store and the pin operations,
`config/agent.toml` keeps `memory_jsonl_dir`, `memory_retention_days`, and
`memory_max_pinned`, and the `/memory` command is still registered. ADR-008 Decision
Detail #27 (docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143) blocks the
destructive removal, so this fence exists to make a partial or silent removal fail CI
instead of passing it. Retention and shape questions stay open in `SHARED-003`,
`SHARED-004`, and `SHARED-005`
(docs/00_governance/governance_03_issue-and-uncertainty-management.md). Delete this file
in the same commit that removes the four layers it enumerates.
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

SESSION_MEMORY_DDL_ITEMS = (
    "CREATE TABLE IF NOT EXISTS memories",
    "CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts",
    "CREATE TABLE IF NOT EXISTS memory_links",
    "CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec",
    "memory_type IN ('semantic','episodic')",
    "pinned      INTEGER NOT NULL DEFAULT 0",
)
LEGACY_MEMORY_MODULES = (
    "jsonl_store.py",
    "import_ops.py",
    "pin_ops.py",
    "config_path.py",
    "rebuild_ops.py",
)
RETIRED_CONFIG_KEYS = (
    "memory_jsonl_dir",
    "memory_retention_days",
    "memory_max_pinned",
)
MEMORY_ROUTE_MARKERS = ('name="/memory"', 'handler="_cmd_memory"')
MEMORY_ROUTE_HANDLERS = (
    "cmd_memory.py",
    "memory_data_ops.py",
    "memory_rebuild_ops.py",
    "memory_status.py",
)

# Owners under the scan roots, measured 2026-11-30 at `398c4681b`. Cache directories are
# excluded because they hold generated copies of scanned source text.
LEGACY_TOKEN_OWNERS = frozenset(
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


def _text_files(root: Path) -> list[Path]:
    """Return every text file under the scan roots of `root`, caches excluded."""
    files: list[Path] = []
    for root_name in SCAN_ROOTS:
        base = root / root_name
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if any(cache in path.parts for cache in CACHE_DIRS):
                continue
            files.append(path)
    return files


def check_session_ddl_elements(schema_sql: Path) -> list[str]:
    """Return the expected Session DDL items present in the schema template text."""
    text = schema_sql.read_text(encoding="utf-8", errors="replace")
    return sorted(item for item in SESSION_MEMORY_DDL_ITEMS if item in text)


def check_legacy_memory_modules(memory_dir: Path) -> list[str]:
    """Return the legacy Agent memory modules present under `memory_dir`."""
    return sorted(
        name for name in LEGACY_MEMORY_MODULES if (memory_dir / name).is_file()
    )


def check_retired_config_keys(agent_toml: Path) -> list[str]:
    """Return the retired-by-policy configuration keys assigned in `agent_toml`."""
    text = agent_toml.read_text(encoding="utf-8", errors="replace")
    assigned = {
        line.split("=", 1)[0].strip() for line in text.splitlines() if "=" in line
    }
    return sorted(key for key in RETIRED_CONFIG_KEYS if key in assigned)


def check_memory_route(commands_dir: Path) -> list[str]:
    """Return the `/memory` route markers found in the command definitions and handlers."""
    found: list[str] = []
    defs = commands_dir / "command_defs_list.py"
    if defs.is_file():
        text = defs.read_text(encoding="utf-8", errors="replace")
        found.extend(marker for marker in MEMORY_ROUTE_MARKERS if marker in text)
    found.extend(
        name for name in MEMORY_ROUTE_HANDLERS if (commands_dir / name).is_file()
    )
    return sorted(found)


def find_legacy_token_owners(repo_root: Path) -> list[str]:
    """Return every `rel:line` under the scan roots that carries a legacy memory token."""
    hits: list[str] = []
    for path in _text_files(repo_root):
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(repo_root)
        for line_no, line in enumerate(text.splitlines(), start=1):
            if any(token in line for token in LEGACY_TOKENS):
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    return sorted(hits)


def _owner_paths(hits: list[str]) -> set[str]:
    """Reduce `rel:line` hits to the owning file paths."""
    return {hit.split(":", 1)[0] for hit in hits}


def test_session_ddl_elements_match_the_enumeration() -> None:
    """The Session DDL still declares the retired memory tables and markers (SHARED-003)."""
    found = check_session_ddl_elements(REPO_ROOT / "scripts/db/schema_sql.py")
    assert found == sorted(SESSION_MEMORY_DDL_ITEMS), (
        "retired DDL items missing:\n"
        + "\n".join(sorted(set(SESSION_MEMORY_DDL_ITEMS) - set(found)))
    )


def test_legacy_memory_modules_match_the_enumeration() -> None:
    """The five legacy Agent memory modules are still present (SHARED-003)."""
    found = check_legacy_memory_modules(REPO_ROOT / "scripts/agent/memory")
    assert found == sorted(LEGACY_MEMORY_MODULES), (
        "legacy modules missing:\n"
        + "\n".join(sorted(set(LEGACY_MEMORY_MODULES) - set(found)))
    )


def test_retired_config_keys_match_the_enumeration() -> None:
    """The three retired-by-policy keys are still assigned (SHARED-003)."""
    found = check_retired_config_keys(REPO_ROOT / "config/agent.toml")
    assert found == sorted(RETIRED_CONFIG_KEYS), "retired keys missing:\n" + "\n".join(
        sorted(set(RETIRED_CONFIG_KEYS) - set(found))
    )


def test_memory_route_match_the_enumeration() -> None:
    """The `/memory` route and its four handler modules are still registered (SHARED-003)."""
    expected = sorted((*MEMORY_ROUTE_MARKERS, *MEMORY_ROUTE_HANDLERS))
    found = check_memory_route(REPO_ROOT / "scripts/agent/commands")
    assert found == expected, "route markers missing:\n" + "\n".join(
        sorted(set(expected) - set(found))
    )


@pytest.mark.repo_scan
def test_legacy_token_owners_match_the_enumeration() -> None:
    """No scanned file may carry a legacy memory token outside the enumerated owners."""
    hits = find_legacy_token_owners(REPO_ROOT)
    owners = _owner_paths(hits)
    extra = sorted(owners - LEGACY_TOKEN_OWNERS)
    missing = sorted(LEGACY_TOKEN_OWNERS - owners)
    assert owners == LEGACY_TOKEN_OWNERS, (
        "legacy memory surface owners changed; extra owners:\n"
        + "\n".join(extra)
        + "\nno longer owners:\n"
        + "\n".join(missing)
    )


def test_ddl_enumeration_fails_when_semantic_is_removed(tmp_path: Path) -> None:
    """A scratch schema without the `semantic` alternative fails the DDL enumeration."""
    scratch = tmp_path / "schema_sql.py"
    scratch.write_text(
        (REPO_ROOT / "scripts/db/schema_sql.py")
        .read_text(encoding="utf-8")
        .replace(
            "CHECK(memory_type IN ('semantic','episodic'))",
            "CHECK(memory_type IN ('episodic'))",
        ),
        encoding="utf-8",
    )
    found = check_session_ddl_elements(scratch)
    assert "memory_type IN ('semantic','episodic')" not in found


def test_module_enumeration_fails_when_a_module_is_renamed(tmp_path: Path) -> None:
    """A scratch memory package missing `pin_ops.py` fails the module enumeration."""
    scratch = tmp_path / "memory"
    scratch.mkdir()
    for name in LEGACY_MEMORY_MODULES:
        if name != "pin_ops.py":
            (scratch / name).write_text("# scratch copy\n", encoding="utf-8")
    found = check_legacy_memory_modules(scratch)
    assert "pin_ops.py" not in found


def test_config_enumeration_fails_when_a_key_is_purged(tmp_path: Path) -> None:
    """A scratch `agent.toml` without `memory_max_pinned` fails the key enumeration."""
    scratch = tmp_path / "agent.toml"
    lines = [
        line
        for line in (REPO_ROOT / "config/agent.toml")
        .read_text(encoding="utf-8")
        .splitlines()
        if not line.startswith("memory_max_pinned =")
    ]
    scratch.write_text("\n".join(lines) + "\n", encoding="utf-8")
    found = check_retired_config_keys(scratch)
    assert "memory_max_pinned" not in found


def test_route_enumeration_fails_when_the_command_is_renamed(tmp_path: Path) -> None:
    """A scratch command definition with a renamed route fails the route enumeration."""
    scratch = tmp_path / "commands"
    scratch.mkdir()
    text = (REPO_ROOT / "scripts/agent/commands/command_defs_list.py").read_text(
        encoding="utf-8"
    )
    (scratch / "command_defs_list.py").write_text(
        text.replace('name="/memory"', 'name="/memory-retired"'), encoding="utf-8"
    )
    for name in MEMORY_ROUTE_HANDLERS:
        (scratch / name).write_text("# scratch handler\n", encoding="utf-8")
    found = check_memory_route(scratch)
    assert 'name="/memory"' not in found


def test_fence_reports_an_owner_outside_the_enumeration(tmp_path: Path) -> None:
    """A scratch file that introduces a legacy token fails the ownership fence."""
    scratch = tmp_path / "scratch"
    module = scratch / "scripts" / "agent" / "memory"
    module.mkdir(parents=True)
    (module / "extra_jsonl.py").write_text(
        "class JsonlMemoryStore:  # scratch\n", encoding="utf-8"
    )
    hits = find_legacy_token_owners(scratch)
    expected_hit = (
        "scripts/agent/memory/extra_jsonl.py:1: class JsonlMemoryStore:  # scratch"
    )
    assert hits == [expected_hit]


def test_fence_fails_when_an_enumerated_owner_is_removed(tmp_path: Path) -> None:
    """A scratch tree that no longer contains an enumerated owner fails the fence."""
    scratch = tmp_path / "scratch"
    root = scratch / "tools"
    root.mkdir(parents=True)
    (root / "only_owner.py").write_text("memory_links # scratch\n", encoding="utf-8")
    owners = _owner_paths(find_legacy_token_owners(scratch))
    assert owners != LEGACY_TOKEN_OWNERS
    assert owners == {"tools/only_owner.py"}
