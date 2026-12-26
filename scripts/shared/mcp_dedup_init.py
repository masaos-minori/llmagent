"""scripts/shared/mcp_dedup_init.py — CLI: initialize and verify the MCP dedup store (deploy/init_db.sh step).

The store is created through the shared loader path (``shared.mcp_dedup``), never by
raw DDL. Every deployed ``*_mcp_server.toml`` must carry a valid ``[dedup]`` table; the
sections are fingerprint-identical, so the store is opened once through the first one
after the whole set is validated. Only ``first_initialization`` and ``healthy`` start
states open; any other pre-existing state aborts (fail-closed). Nothing is migrated,
archived or deleted here. Used through the llmctl binary, so production needs no
Python source tree.
"""

from __future__ import annotations

import glob
import sqlite3
import sys
import tomllib
from pathlib import Path

from shared.config_loader import ConfigMissingError, ConfigParseError
from shared.mcp_dedup import DedupStoreError, open_dedup_store
from shared.mcp_dedup_config import load_dedup_section
from shared.mcp_dedup_schema import _INSTALL_MARKER_NAME, _USER_VERSION
from shared.runtime_paths import resolve_config_dir


def _out(text: str) -> None:
    sys.stdout.write(f"{text}\n")


def _err(text: str) -> None:
    sys.stderr.write(f"{text}\n")


def _store_problems(path: Path) -> list[str]:
    """Return what is wrong with the opened store files (empty when verified)."""
    problems: list[str] = []
    if not path.is_file():
        problems.append(f"store file missing: {path}")
    else:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            has_identity = (
                conn.execute("SELECT 1 FROM store_meta LIMIT 1").fetchone() is not None
            )
        finally:
            conn.close()
        if user_version != _USER_VERSION:
            problems.append(
                f"PRAGMA user_version={user_version}, expected {_USER_VERSION}"
            )
        if not has_identity:
            problems.append("store_meta carries no identity row")
    marker = path.parent / _INSTALL_MARKER_NAME
    if not marker.is_file():
        problems.append(f"installation marker missing: {marker}")
    return problems


def main() -> int:
    """Validate the dedup config set, open the store, and verify it."""
    config_dir = resolve_config_dir()
    sections = []
    try:
        for name_path in sorted(glob.glob(str(config_dir / "*_mcp_server.toml"))):
            name = Path(name_path).name
            with Path(name_path).open("rb") as fh:
                data = tomllib.load(fh)
            sections.append((name, load_dedup_section(data.get("dedup"), name)))
    except (ConfigMissingError, ConfigParseError) as exc:
        _err(f"[gate] dedup config validation failed: {exc}")
        return 1
    if not sections:
        _err(f"[gate] no [dedup] table found in any {config_dir}/*_mcp_server.toml")
        return 1
    _out(f"dedup config: validated {len(sections)} server [dedup] table(s)")
    try:
        store = open_dedup_store(sections[0][1])
    except DedupStoreError as exc:
        _err(f"[gate] {exc}")
        _err(
            "Automatic migration and version stamping are not supported. Stop the"
            " service, archive the reported store, resolve it with the operator"
            " procedure in docs/41_db/db_08_active_databases.md, then re-run this"
            " script."
        )
        return 1
    try:
        path = Path(store.db_path)
        _out(f"dedup store: state={store.start_state} path={path}")
        problems = _store_problems(path)
        for problem in problems:
            _err(f"[gate] dedup store verification failed: {problem}")
        if problems:
            return 1
        _out(
            f"OK: dedup store verified (identity row, PRAGMA user_version="
            f"{_USER_VERSION}, marker {_INSTALL_MARKER_NAME})"
        )
        return 0
    finally:
        store.close()


if __name__ == "__main__":
    sys.exit(main())
