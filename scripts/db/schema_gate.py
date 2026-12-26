"""scripts/db/schema_gate.py — CLI gate: compare SQLite files with the canonical schema fingerprint.

Used by deploy/init_db.sh and deploy/setup_services.sh through the llmctl binary, so
production needs no Python source tree. Read-only and fail-closed: a database that is
missing or whose shape differs from the canonical DDL makes the gate exit non-zero,
and nothing is written, migrated or re-stamped.

Usage:
    python -m db.schema_gate workflow <workflow.sqlite>
    python -m db.schema_gate agent <db_dir>      # workflow, rag and session databases

The ``agent`` form reads config/agent.toml (this entry point owns that file) to choose
the session schema variant.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from collections.abc import Sequence
from pathlib import Path

from shared.config_loader import ConfigLoader
from shared.schema_fingerprint import assert_matches

from db.config import build_db_config
from db.schema_sql import build_workflow_schema_sql, canonical_ddl


def _check(path: Path, ddl: str, label: str) -> bool:
    """Return True when the database at ``path`` matches ``ddl`` exactly."""
    if not path.is_file():
        sys.stderr.write(f"[gate] missing database: {path}\n")
        return False
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        assert_matches(conn, ddl, label=label)
    except RuntimeError as exc:
        sys.stderr.write(f"[gate] {exc}\n")
        return False
    finally:
        conn.close()
    return True


def check_workflow(db_file: Path) -> int:
    """Gate the workflow database; return the process exit code."""
    ok = _check(db_file, build_workflow_schema_sql(), "workflow.sqlite")
    return 0 if ok else 1


def check_agent_databases(deploy_db: Path) -> int:
    """Gate the workflow, rag and session databases; return the exit code."""
    # The session fingerprint target follows the configured vector schema mode.
    db_cfg = build_db_config(ConfigLoader().load("agent.toml"))
    targets = {
        "workflow.sqlite": canonical_ddl("workflow"),
        "rag.sqlite": canonical_ddl("rag"),
        "session.sqlite": canonical_ddl(
            "session", vector_enabled=db_cfg.session_vector_enabled
        ),
    }
    results = [
        _check(deploy_db / name, ddl, name) for name, ddl in sorted(targets.items())
    ]
    return 0 if all(results) else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the gate named on the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="target", required=True)
    sub.add_parser("workflow").add_argument("path", type=Path)
    sub.add_parser("agent").add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.target == "workflow":
        return check_workflow(args.path)
    return check_agent_databases(args.path)


if __name__ == "__main__":
    ConfigLoader.restrict_to("agent.toml")
    sys.exit(main())
