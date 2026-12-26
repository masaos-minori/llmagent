#!/usr/bin/env python3
"""check_db_separation.py — Verify the ADR-008 SQLite store separation boundaries.

Statically verifies that the logical databases — the four core ones (rag,
session, workflow, eventbus), the disposable mcp_dedup store, and the
Markdown-derived mdq store — stay physically and logically separated:

  1. Table ownership: the tables created by each database's schema DDL equal the
     canonical ownership inventory below (a table placed in the wrong database, or
     an unregistered table, is reported).
  2. Cross-DB references: no DDL REFERENCES clause targets a table owned by
     another database.
  3. Physical path separation: the configured/default DB paths are distinct
     files named after their database (`rag.sqlite`, ..., `mcp_dedup.sqlite`),
     and every registered db path key under `config/*.toml` points to the file
     named after its database (the `*_db_path` regex plus the explicit
     DB_PATH_REGISTRATIONS for bare `db_path` keys like the per-server
     `[dedup]` tables).
  4. sqlite-vec scope: `vec0` virtual tables exist only where the inventory
     registers them, `SQLiteHelper` loads the extension by default only for `rag`
     and `session` (the databases that own a vec0 table),
     and an explicit `load_vec=True` appears only in sanctioned call sites.
  5. Cross-DB access in code: no `ATTACH` statement and no schema-qualified
     `FROM`/`JOIN` (`rag.`, `session.`, `workflow.`, `eventbus.`, `mdq.`) in
     `scripts/`.
  6. Table-name overlap: no table name is created by two stores outside the
     `SHARED_TABLE_NAMES` allowlist (the legitimate rag/mdq shared-name pair).
  7. Connection owner: every `sqlite3.connect` call site in `scripts/` is in a
     store's owner module set or in a recorded exception with a reason (decided by
     module membership, resolved through imports and aliases; PRAGMA placement is a
     written rule in docs/41_db/db_08_active_databases.md, not checked here).

Rule: ADR-008 INV-01 to INV-05 and INV-08 (docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md);
the connection-owner rule is in docs/41_db/db_08_active_databases.md.
mcp_dedup is ADR-008's disposable store: registered here for ownership and path
coverage without changing the four-DB contract.

Usage:
    uv run python tools/check_db_separation.py
    uv run python tools/check_db_separation.py --format json

Exit codes:
    0  No violations found
    1  Violations detected
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import orjson

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
CONFIG_DIR = REPO_ROOT / "config"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

# Canonical table ownership (ADR-008 Decision #1 to #4). Update together with the
# ADR when a table is added to or moved between databases.
TABLE_OWNERSHIP: dict[str, frozenset[str]] = {
    "rag": frozenset({"documents", "chunks", "chunks_vec", "chunks_fts"}),
    "session": frozenset(
        {
            "sessions",
            "messages",
            "session_diagnostics",
            "episodic_events",
            "episodic_relations",
            "episodic_events_fts",
            "episodic_events_vec",
        }
    ),
    "workflow": frozenset(
        {
            "tasks",
            "attempts",
            "processed_events",
            "artifacts",
            "tool_call_state",
        }
    ),
    "eventbus": frozenset(
        {
            "events",
            "consumer_delivery",
            "consumer_offsets",
            "dlq_outbox",
            "retention_participants",
            "retention_state",
        },
    ),
    # ADR-008 disposable store (mcpdl002): the dedup ledger and its identity
    # tables. Each name maps to exactly one database (the ledger rename
    # dedup_call_state removed the old collision with workflow's
    # tool_call_state).
    "mcp_dedup": frozenset({"dedup_call_state", "store_meta", "call_attempt_history"}),
    # ADR-008 derived store (adrr009): the Markdown-derived document mirror.
    # documents, chunks, and chunks_fts are shared with rag.sqlite under
    # SHARED_TABLE_NAMES below; index_state is mdq-only.
    "mdq": frozenset({"documents", "chunks", "chunks_fts", "index_state"}),
    # ADR-018 audit store: the canonical audit tables. store_meta is the
    # per-store identity table shared in name with mcp_dedup.sqlite under
    # SHARED_TABLE_NAMES below.
    "audit": frozenset(
        {
            "audit_events",
            "audit_stream_heads",
            "audit_retention_state",
            "audit_retention_anchors",
            "audit_legal_holds",
            "store_meta",
        }
    ),
}

# Virtual tables backed by the sqlite-vec extension, by owning database.
VEC_TABLES: dict[str, frozenset[str]] = {
    "rag": frozenset({"chunks_vec"}),
    "session": frozenset({"episodic_events_vec"}),
}

# Table names two stores legitimately create, and the only pair allowed to share
# each one (ADR-008 lists the same three names for rag.sqlite and mdq.sqlite,
# :449 and :454). INV-19 prohibits shared paths and cross-store access, not
# shared names.
SHARED_TABLE_NAMES: dict[str, frozenset[str]] = {
    "documents": frozenset({"rag", "mdq"}),
    "chunks": frozenset({"rag", "mdq"}),
    "chunks_fts": frozenset({"rag", "mdq"}),
    # store_meta is the per-store identity table: each store creates its own in
    # its own database (mcp_dedup.sqlite and audit.sqlite), which is name
    # sharing, not cross-store access.
    "store_meta": frozenset({"mcp_dedup", "audit"}),
}

# Sanctioned explicit `load_vec=True` call sites (path relative to the repo root).
LOAD_VEC_SANCTIONED: frozenset[str] = frozenset({"scripts/db/create_schema.py"})

# Check 7: call names that open a connection, and the modules allowed to call them.
CONNECT_CALLS: frozenset[str] = frozenset({"sqlite3.connect"})
CONNECTION_EXCEPTION_CATEGORIES: frozenset[str] = frozenset(
    {"in-memory", "backup-copy", "read-only"}
)
CONNECTION_OWNERS: dict[str, frozenset[str]] = {
    "rag": frozenset({"scripts/db/helper.py"}),
    "session": frozenset({"scripts/db/helper.py"}),
    "workflow": frozenset({"scripts/db/helper.py"}),
    "eventbus": frozenset({"scripts/eventbus/db_conn.py"}),
    "audit": frozenset(
        {
            "scripts/audit_store/store.py",
            "scripts/audit_store/maintenance_store.py",
            "scripts/audit_store/maintenance_backup.py",
        }
    ),
    "mdq": frozenset(
        {
            "scripts/mcp_servers/mdq/mdq_service.py",
            "scripts/mcp_servers/mdq/health_check.py",
        }
    ),
    "mcp_dedup": frozenset({"scripts/shared/mcp_dedup.py"}),
}


@dataclasses.dataclass(frozen=True)
class ConnectionException:
    """A non-owner module allowed to open connections, with its category and reason."""

    module: str
    category: str
    reason: str


CONNECTION_EXCEPTIONS: tuple[ConnectionException, ...] = (
    ConnectionException(
        "scripts/db/rotation.py",
        "backup-copy",
        "SQLite backup-API copy of a store file",
    ),
    ConnectionException(
        "scripts/db/recovery_drill.py",
        "read-only",
        "read-only diagnostic of an isolated restored copy",
    ),
    ConnectionException(
        "scripts/db/schema_gate.py",
        "read-only",
        "deploy gate comparing a store file with its canonical schema fingerprint",
    ),
    ConnectionException(
        "scripts/eventbus/db_tools.py",
        "read-only",
        "read-only integrity check of the Event Bus store",
    ),
    ConnectionException(
        "scripts/eventbus/db_tools.py",
        "backup-copy",
        "SQLite backup-API copy of the Event Bus store",
    ),
    ConnectionException(
        "scripts/shared/schema_fingerprint.py",
        "in-memory",
        "opens only in-memory scratch databases",
    ),
    ConnectionException(
        "scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py",
        "read-only",
        "the helper logs the extension path on a load failure and the probe must "
        "not log the database or extension path",
    ),
)

_CREATE_RE = re.compile(
    r"CREATE\s+(?P<virtual>VIRTUAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"(?P<name>\w+)(?P<using>\s+USING\s+(?P<module>\w+))?",
    re.IGNORECASE,
)
_REFERENCES_RE = re.compile(r"\bREFERENCES\s+(?P<name>\w+)", re.IGNORECASE)
_ATTACH_RE = re.compile(r"\bATTACH\s+(?:DATABASE\s+)?\S+\s+AS\s+\w+", re.IGNORECASE)
_QUALIFIED_RE = re.compile(
    r"\b(?:FROM|JOIN)\s+(?:rag|session|workflow|eventbus|mdq|mcp_dedup|audit)\.\w+",
    re.IGNORECASE,
)
_LOAD_VEC_TRUE_RE = re.compile(r"\bload_vec\s*=\s*True\b")
_DEFAULT_LOAD_VEC_RE = re.compile(
    r"self\._default_load_vec\s*=\s*resolved\s+in\s*"
    r"\(\s*[\"']rag[\"']\s*,\s*[\"']session[\"']\s*\)"
)
# The vector-disabled session mode (ADR-008 DD-09, DD-24): the helper must switch the
# default sqlite-vec load off for a session helper whose DbConfig disables the mode.
_SESSION_VEC_MODE_RE = re.compile(
    r"resolved\s*==\s*[\"']session[\"']\s+and\s+not\s+db_cfg\.session_vector_enabled"
)
_DB_PATH_KEY_RE = re.compile(r"^(?P<db>rag|session|workflow|eventbus)_db_path$")
# Explicit (config file, leaf key) -> database registrations for db path keys
# that do not carry the database name in the key itself (ADR-008 keeps the
# regex tight instead of matching every bare `db_path`).
DB_PATH_REGISTRATIONS: dict[tuple[str, str], str] = {
    ("eventbus.toml", "db_path"): "eventbus",
    # Per-server [dedup] tables (REQ-003): each of the ten MCP server configs
    # owns its own reference to the one shared mcp_dedup store.
    ("cicd_mcp_server.toml", "db_path"): "mcp_dedup",
    ("file_delete_mcp_server.toml", "db_path"): "mcp_dedup",
    ("file_read_mcp_server.toml", "db_path"): "mcp_dedup",
    ("file_write_mcp_server.toml", "db_path"): "mcp_dedup",
    ("git_mcp_server.toml", "db_path"): "mcp_dedup",
    ("github_mcp_server.toml", "db_path"): "mcp_dedup",
    ("mdq_mcp_server.toml", "db_path"): "mcp_dedup",
    ("rag_pipeline_mcp_server.toml", "db_path"): "mcp_dedup",
    ("shell_mcp_server.toml", "db_path"): "mcp_dedup",
    ("web_search_mcp_server.toml", "db_path"): "mcp_dedup",
    # ADR-018 INV-02: the audit store has no config path key; its path is
    # argument-passed, so there is no (config file, leaf key) pair to register.
    # Recorded here as the no-config-key domain so the inventory names it.
}


def _schema_ddl() -> dict[str, str]:
    """Return the schema DDL text per database."""
    import audit_store.ddl as audit_ddl  # noqa: PLC0415
    import db.schema_sql as schema_sql  # noqa: PLC0415
    from shared.mcp_dedup import _CANONICAL_DDL  # noqa: PLC0415
    from shared.mdq_schema import MDQ_CANONICAL_DDL  # noqa: PLC0415

    return {
        "rag": schema_sql.build_rag_schema_sql(8),
        "session": schema_sql.build_session_schema_sql(8),
        "workflow": schema_sql.build_workflow_schema_sql(),
        "eventbus": (REPO_ROOT / "scripts" / "eventbus" / "schema.sql").read_text(
            encoding="utf-8"
        ),
        "mcp_dedup": _CANONICAL_DDL,
        "mdq": MDQ_CANONICAL_DDL,
        "audit": audit_ddl.AUDIT_CANONICAL_DDL,
    }


def _strip_sql_comments(sql: str) -> str:
    """Remove `--` line comments so commented DDL is not parsed."""
    return re.sub(r"--[^\n]*", "", sql)


def check_table_ownership(ddl: dict[str, str]) -> list[str]:
    """Check 1 and 2: table placement, vec0 scope, and cross-DB REFERENCES."""
    problems: list[str] = []
    created: dict[str, set[str]] = {}
    for db_name, sql in ddl.items():
        sql = _strip_sql_comments(sql)
        tables: set[str] = set()
        for m in _CREATE_RE.finditer(sql):
            tables.add(m.group("name"))
            module = (m.group("module") or "").lower()
            if module == "vec0" and m.group("name") not in VEC_TABLES.get(
                db_name, frozenset()
            ):
                problems.append(
                    f"[vec-scope] vec0 table {m.group('name')!r} is created in "
                    f"{db_name}.sqlite but is not registered in VEC_TABLES"
                )
        created[db_name] = tables
        expected = TABLE_OWNERSHIP[db_name]
        for name in sorted(tables - expected):
            owner = next((d for d, t in TABLE_OWNERSHIP.items() if name in t), None)
            where = f"belongs to {owner}.sqlite" if owner else "is not in the inventory"
            problems.append(
                f"[table-ownership] {db_name}.sqlite creates table {name!r}, which {where}"
            )
        for name in sorted(expected - tables):
            problems.append(
                f"[table-ownership] {db_name}.sqlite no longer creates inventory table {name!r}"
            )
        for m in _REFERENCES_RE.finditer(sql):
            target = m.group("name")
            if target not in tables and target not in expected:
                owner = next(
                    (d for d, t in TABLE_OWNERSHIP.items() if target in t), None
                )
                if owner and owner != db_name:
                    problems.append(
                        f"[cross-db-fk] {db_name}.sqlite REFERENCES {target!r}, "
                        f"owned by {owner}.sqlite"
                    )
    return problems


def _normalize(path: str) -> str:
    return str(Path(path))


def check_db_paths() -> list[str]:
    """Check 3: distinct physical files, each named after its database."""
    problems: list[str] = []
    from db.config import DbConfig  # noqa: PLC0415

    defaults = {f.name: f.default for f in dataclasses.fields(DbConfig)}
    paths: dict[str, str] = {
        "rag": "",
        "session": "",
        "workflow": str(defaults["workflow_db_path"]),
        "eventbus": "",
        "mcp_dedup": "",
        "mdq": "",
        # ADR-018 audit store: no config path key (INV-02), so the config scan
        # cannot find it; the path is argument-passed. The entry records the
        # domain in the inventory with no configured value.
        "audit": "",
    }
    # eventbus.sqlite belongs to the EventBus service: its path is the db_path of
    # config/eventbus.toml, never a key of agent.toml.
    eventbus_toml = CONFIG_DIR / "eventbus.toml"
    if eventbus_toml.is_file():
        eventbus_data = tomllib.loads(eventbus_toml.read_text(encoding="utf-8"))
        configured_path = eventbus_data.get("db_path")
        if isinstance(configured_path, str):
            paths["eventbus"] = configured_path
            if Path(configured_path).name != "eventbus.sqlite":
                problems.append(
                    f"[db-path] config/eventbus.toml: db_path = {configured_path!r} "
                    "is not named eventbus.sqlite"
                )
    # mcp_dedup.sqlite belongs to the disposable dedup store: its path is the
    # db_path of every config/*_mcp_server.toml [dedup] table
    # (DB_PATH_REGISTRATIONS); an existing server file without the table, or
    # server files disagreeing on the path, is a finding.
    dedup_paths: dict[str, str] = {}
    for (toml_name, _leaf_key), db_name in DB_PATH_REGISTRATIONS.items():
        if db_name != "mcp_dedup":
            continue
        server_toml = CONFIG_DIR / toml_name
        if not server_toml.is_file():
            continue
        server_data = tomllib.loads(server_toml.read_text(encoding="utf-8"))
        dedup_table = server_data.get("dedup")
        if isinstance(dedup_table, dict) and isinstance(
            dedup_table.get("db_path"), str
        ):
            dedup_paths[toml_name] = dedup_table["db_path"]
        else:
            problems.append(
                f"[db-path] config/{toml_name}: carries no [dedup] db_path table"
            )
    if dedup_paths:
        paths["mcp_dedup"] = next(iter(dedup_paths.values()))
        if len(set(dedup_paths.values())) > 1:
            problems.append(
                "[db-path] server [dedup].db_path values disagree: "
                + ", ".join(f"{k}={v!r}" for k, v in sorted(dedup_paths.items()))
            )
    # mdq.sqlite belongs to the Markdown-derived MDQ store: its path is the top-level
    # db_path of config/mdq_mcp_server.toml, read here rather than through _flatten(),
    # which keeps only the last db_path in a file that legitimately holds two of them.
    mdq_toml = CONFIG_DIR / "mdq_mcp_server.toml"
    if mdq_toml.is_file():
        mdq_data = tomllib.loads(mdq_toml.read_text(encoding="utf-8"))
        configured_mdq = mdq_data.get("db_path")
        if isinstance(configured_mdq, str):
            paths["mdq"] = configured_mdq
            if Path(configured_mdq).name != "mdq.sqlite":
                problems.append(
                    f"[db-path] config/mdq_mcp_server.toml: db_path = "
                    f"{configured_mdq!r} is not named mdq.sqlite"
                )
    agent_toml = CONFIG_DIR / "agent.toml"
    if agent_toml.is_file():
        data = tomllib.loads(agent_toml.read_text(encoding="utf-8"))
        flat = _flatten(data)
        for key, value in flat.items():
            m = _DB_PATH_KEY_RE.match(key)
            if m and isinstance(value, str):
                paths[m.group("db")] = value
    for db_name, path in paths.items():
        if not path:
            # The audit domain is registered in the inventory with no configured
            # value: its path is argument-passed, so no key can be missing.
            if db_name == "audit":
                continue
            registered = DB_PATH_REGISTRATIONS.get((f"{db_name}.toml", "db_path"))
            if db_name == "mdq":
                source = "config/mdq_mcp_server.toml db_path"
            else:
                source = (
                    f"config/{db_name}.toml db_path"
                    if registered == db_name
                    else f"{db_name}_db_path"
                )
            problems.append(f"[db-path] {source} is not configured")
    configured = {d: _normalize(p) for d, p in paths.items() if p}
    seen: dict[str, str] = {}
    for db_name, path in configured.items():
        if path in seen:
            problems.append(
                f"[db-path] {db_name} and {seen[path]} point to the same file {path}"
            )
        seen[path] = db_name
    for toml_path in sorted(CONFIG_DIR.glob("*.toml")):
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
        for key, value in _flatten(data).items():
            m = _DB_PATH_KEY_RE.match(key)
            scanned_db: str | None = None
            if m:
                scanned_db = m.group("db")
            else:
                scanned_db = DB_PATH_REGISTRATIONS.get((toml_path.name, key))
            if scanned_db and isinstance(value, str):
                expected_name = f"{scanned_db}.sqlite"
                if Path(value).name != expected_name:
                    rel = toml_path.relative_to(REPO_ROOT)
                    problems.append(
                        f"[db-path] {rel}: {key} = {value!r} is not named {expected_name}"
                    )
    return problems


def _flatten(data: dict[str, Any]) -> dict[str, Any]:
    """Flatten nested TOML tables into leaf key -> value (last key wins)."""
    flat: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            flat.update(_flatten(value))
        else:
            flat[key] = value
    return flat


def check_vec_loading() -> list[str]:
    """Check 4: sqlite-vec default scope and explicit load_vec=True call sites."""
    problems: list[str] = []
    helper = SCRIPTS_DIR / "db" / "helper.py"
    helper_text = helper.read_text(encoding="utf-8")
    if not _DEFAULT_LOAD_VEC_RE.search(helper_text):
        problems.append(
            "[vec-scope] scripts/db/helper.py no longer sets "
            '`self._default_load_vec = resolved in ("rag", "session")`'
        )
    if not _SESSION_VEC_MODE_RE.search(helper_text):
        problems.append(
            "[vec-scope] scripts/db/helper.py no longer turns the default load off "
            "for a session helper when `session_vector_enabled` is false"
        )
    for py in sorted(SCRIPTS_DIR.rglob("*.py")):
        rel = py.relative_to(REPO_ROOT).as_posix()
        if rel in LOAD_VEC_SANCTIONED or rel == "scripts/db/helper.py":
            continue
        for lineno, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            if _LOAD_VEC_TRUE_RE.search(line):
                problems.append(
                    f"[vec-scope] {rel}:{lineno}: explicit load_vec=True outside "
                    "LOAD_VEC_SANCTIONED"
                )
    return problems


def _docstring_nodes(tree: ast.AST) -> set[int]:
    """Return ids of the Constant nodes that are module/class/function docstrings."""
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                ids.add(id(first.value))
    return ids


def check_cross_db_access() -> list[str]:
    """Check 5: ATTACH and schema-qualified FROM/JOIN inside SQL string literals."""
    problems: list[str] = []
    for py in sorted(SCRIPTS_DIR.rglob("*.py")):
        rel = py.relative_to(REPO_ROOT).as_posix()
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        docstrings = _docstring_nodes(tree)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            if id(node) in docstrings:
                continue
            if _ATTACH_RE.search(node.value):
                problems.append(
                    f"[cross-db-access] {rel}:{node.lineno}: ATTACH statement"
                )
            if _QUALIFIED_RE.search(node.value):
                problems.append(
                    f"[cross-db-access] {rel}:{node.lineno}: schema-qualified table access"
                )
    return problems


def check_table_name_overlaps(ddl: dict[str, str]) -> list[str]:
    """Check 6: one table name created by two stores outside SHARED_TABLE_NAMES."""
    problems: list[str] = []
    creators: dict[str, list[str]] = {}
    for db_name, sql in ddl.items():
        for m in _CREATE_RE.finditer(_strip_sql_comments(sql)):
            creators.setdefault(m.group("name"), []).append(db_name)
    for name, dbs in sorted(creators.items()):
        if len(dbs) < 2:
            continue
        allowed = SHARED_TABLE_NAMES.get(name)
        if allowed is not None and frozenset(dbs) == allowed:
            continue
        problems.append(
            f"[table-name-overlap] {name!r} is created in "
            + ", ".join(f"{d}.sqlite" for d in sorted(dbs))
        )
    return problems


def _connect_call_lines(tree: ast.AST) -> list[int]:
    """Line numbers of calls that resolve to a name in CONNECT_CALLS.

    Names resolve through `import x [as y]` and `from x import y [as z]`; only
    `ast.Call` nodes count, so comment and docstring text is never reported.
    """
    bindings: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                bindings[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for a in node.names:
                bindings[a.asname or a.name] = f"{node.module}.{a.name}"
    lines: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        parts: list[str] = []
        func: ast.expr = node.func
        while isinstance(func, ast.Attribute):
            parts.append(func.attr)
            func = func.value
        if not isinstance(func, ast.Name) or func.id not in bindings:
            continue
        name = ".".join([bindings[func.id], *reversed(parts)])
        if name in CONNECT_CALLS:
            lines.append(node.lineno)
    return lines


def _exception_record_problems(
    exceptions: tuple[ConnectionException, ...],
) -> list[str]:
    problems: list[str] = []
    for rec in exceptions:
        if not rec.reason.strip():
            problems.append(
                f"[connection-owner] exception record for {rec.module} has no reason"
            )
        if rec.category not in CONNECTION_EXCEPTION_CATEGORIES:
            problems.append(
                f"[connection-owner] exception record for {rec.module} "
                f"has unknown category {rec.category!r}"
            )
    return problems


def check_connection_owners(
    root: Path = REPO_ROOT,
    owners: dict[str, frozenset[str]] = CONNECTION_OWNERS,
    exceptions: tuple[ConnectionException, ...] = CONNECTION_EXCEPTIONS,
) -> list[str]:
    """Check 7: `sqlite3.connect` call sites outside the connection-owner sets."""
    problems = _exception_record_problems(exceptions)
    allowed = {m for mods in owners.values() for m in mods}
    allowed |= {rec.module for rec in exceptions}
    for py in sorted((root / "scripts").rglob("*.py")):
        rel = py.relative_to(root).as_posix()
        if rel in allowed:
            continue
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for line in _connect_call_lines(tree):
            problems.append(
                f"[connection-owner] {rel}:{line}: sqlite3.connect outside the "
                'connection-owner module set (see db_08 "Connection owner")'
            )
    return problems


def run_checks() -> list[str]:
    """Run every check and return the combined problem list."""
    ddl = _schema_ddl()
    return (
        check_table_ownership(ddl)
        + check_db_paths()
        + check_vec_loading()
        + check_cross_db_access()
        + check_table_name_overlaps(ddl)
        + check_connection_owners()
    )


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    problems = run_checks()
    if args.format == "json":
        sys.stdout.write(orjson.dumps({"violations": problems}).decode() + "\n")
    elif problems:
        for p in problems:
            sys.stdout.write(p + "\n")
        sys.stdout.write(f"{len(problems)} violation(s) found\n")
    else:
        sys.stdout.write("No violations found\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
