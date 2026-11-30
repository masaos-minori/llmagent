"""tests/mcp_servers/mdq/test_mdq_rag_boundary.py
Boundary enforcement: MDQ/RAG cross-DB access and agent-layer direct DB access.

Each decision is taken from the parsed tree through `_boundary_ast`, not from text:
comment and docstring text cannot produce a violation, and an alias resolves to the
package it binds to. Exceptions are records carrying rule, module, reason, owner, and
expiry; an expired, incomplete, or missing-module record fails.

The scan covers `mcp_servers/mdq`, `mcp_servers/rag_pipeline`, `agent`, and `shared`.
The database-owning set also names `db` and `eventbus`, which this scan does not read,
so a record can name only a module inside the scanned set, and access is decided only
for those modules.

Source: plans/done/20261127-192529_mdqmcp009_mdq-rag-boundary-rules.md.
"""

from __future__ import annotations

import ast
from datetime import date
from pathlib import Path

import pytest

from tests.mcp_servers.mdq._boundary_ast import (
    CallSite,
    ExceptionRecord,
    ModuleDecision,
    analyze,
    connection_call_sites,
    resolve_imports,
)

pytestmark = [pytest.mark.repo_scan, pytest.mark.contract]

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "scripts"

# Rule ids: the import-direction ids are the `.importlinter` contract names, so a
# failing gate names the direction; the other ids name what this test enforces.
IMPORT_RULES = {
    "mcp_servers/mdq": ("mdq-no-rag", ("rag", "mcp_servers.rag_pipeline")),
    "mcp_servers/rag_pipeline": ("rag_pipeline-no-mdq", ("mcp_servers.mdq",)),
    "agent": ("agent-no-mdq", ("mcp_servers.mdq",)),
}
STORE_RULE = "no-connection-to-another-layers-store"
CONNECTION_RULE = "no-direct-connection"
RAG_ACCESS_RULE = "agent-rag-access-only-through-maintenance-service"

# A record is scoped by rule and module, so a store finding is covered only by the
# record granted under the rule the access falls under. Agent access to the RAG store
# is decided by RAG_ACCESS_RULE in the maintenance-service test.
STORE_RECORD_RULES = {
    "mcp_servers/mdq": STORE_RULE,
    "mcp_servers/rag_pipeline": STORE_RULE,
    "agent": STORE_RULE,
    "shared": CONNECTION_RULE,
}

# Call names that count as creating or opening a store are policy, so they live here
# and the helper only resolves what a call refers to.
CONNECT_TARGETS = frozenset({"sqlite3.connect"})
HELPER_TARGETS = frozenset({"db.helper.SQLiteHelper"})
STORE_TARGETS = CONNECT_TARGETS | HELPER_TARGETS

# Store names a scanned layer does not own; a layer that owns its store may reach it.
# Agent access to the RAG store is decided by RAG_ACCESS_RULE, not here, so only the
# MDQ store is foreign to it.
KNOWN_STORES = frozenset({"rag", "mdq"})
FOREIGN_STORES = {
    "mcp_servers/mdq": frozenset({"rag"}),
    "mcp_servers/rag_pipeline": frozenset({"mdq"}),
    "agent": frozenset({"mdq"}),
    "shared": frozenset({"rag", "mdq"}),
}

RECORD_FIELDS = ("rule", "module", "reason", "owner", "expiry")
UNACCEPTABLE_OWNERS = ("Team", "Unassigned")

EXCEPTIONS: tuple[ExceptionRecord, ...] = (
    ExceptionRecord(
        rule=RAG_ACCESS_RULE,
        module="scripts/agent/services/rag_maintenance_service.py",
        reason=(
            "Administrative maintenance commands reach the RAG store through this "
            'service only (`SQLiteHelper("rag")`); normal operation goes through '
            "MCP tools."
        ),
        owner="Masao SUGIMOTO",
        expiry=date(2027, 2, 28),
    ),
    ExceptionRecord(
        rule=CONNECTION_RULE,
        module="scripts/shared/schema_fingerprint.py",
        reason=(
            "Shared schema-shape validator (adrrev005): opens only in-memory "
            "databases and the connections its callers pass, never an MDQ or RAG "
            "store file."
        ),
        owner="Masao SUGIMOTO",
        expiry=date(2027, 2, 28),
    ),
    ExceptionRecord(
        rule=CONNECTION_RULE,
        module="scripts/shared/mcp_dedup.py",
        reason=(
            "Shared tool-call-state store (toolexec001): connects only to its own "
            "store file, the [dedup] db_path contract (dedup_db_dir()/mcp_dedup.sqlite)."
        ),
        owner="Masao SUGIMOTO",
        expiry=date(2027, 2, 28),
    ),
)


def _py_files(subdir: str) -> list[Path]:
    return list((SCRIPTS / subdir).rglob("*.py"))


def _decisions(subdir: str) -> list[ModuleDecision]:
    return [analyze(path) for path in _py_files(subdir)]


def _module_name(decision: ModuleDecision) -> str:
    return str(decision.path.relative_to(ROOT))


def _record(rule: str, module: str) -> ExceptionRecord | None:
    for record in EXCEPTIONS:
        if record.rule == rule and record.module == module:
            return record
    return None


def _missing_fields(record: ExceptionRecord) -> str:
    missing = [field for field in RECORD_FIELDS if not getattr(record, field)]
    if not missing:
        return ""
    return f"{record.rule}: {record.module} is missing {', '.join(missing)}"


def _owner_problem(record: ExceptionRecord) -> str:
    if record.owner in UNACCEPTABLE_OWNERS:
        return f"{record.rule}: {record.module} owner {record.owner!r} is not a person"
    return ""


def _expired_problem(record: ExceptionRecord) -> str:
    # The run date is the point of the check: a lapsed record must fail CI (AC-3).
    if record.expiry < date.today():
        return (
            f"{record.rule}: {record.module} expired {record.expiry} "
            f"(owner {record.owner})"
        )
    return ""


def _missing_module_problem(record: ExceptionRecord) -> str:
    if not (ROOT / record.module).is_file():
        return (
            f"{record.rule}: {record.module} names a module that no longer exists "
            f"(owner {record.owner}, expires {record.expiry})"
        )
    return ""


def _record_problem(record: ExceptionRecord) -> str:
    """The record fails when incomplete, expired, or naming a missing module."""
    return (
        _missing_fields(record)
        or _owner_problem(record)
        or _expired_problem(record)
        or _missing_module_problem(record)
    )


def _record_finding(rule: str, decision: ModuleDecision, site: CallSite) -> str:
    """Failure message naming the rule, the module, the owner, and the expiry."""
    module = _module_name(decision)
    record = _record(rule, module)
    if record is None:
        return f"{rule}: {module}:{site.line} has no exception record"
    return _record_problem(record)


def _store_of(site: CallSite) -> str | None:
    """The store a call names, when its argument is statically resolvable.

    A db name for the helper factory, a store file name for a connection. A target
    built at runtime is not a name.
    """
    if site.argument is None:
        return None
    store = site.argument.removesuffix(".sqlite")
    return store if store in KNOWN_STORES else None


def _forbidden_hit(name: str, packages: tuple[str, ...]) -> bool:
    return any(name == pkg or name.startswith(f"{pkg}.") for pkg in packages)


def _call_sites(decision: ModuleDecision, targets: frozenset[str]) -> list[CallSite]:
    """The resolved call sites whose callee is one of the names the rule counts."""
    return [site for site in decision.calls if site.callee in targets]


def _store_hits(subdir: str) -> list[str]:
    """A store the layer does not own, reached through a resolved call site.

    A site is covered when a record names that module under the rule that can cover
    the layer's store access, which is what keeps the sanctioned maintenance service
    covered while another agent module reaching the same store is a finding.
    """
    rule = STORE_RECORD_RULES[subdir]
    hits: list[str] = []
    for decision in _decisions(subdir):
        for site in _call_sites(decision, STORE_TARGETS):
            store = _store_of(site)
            if store in FOREIGN_STORES[subdir]:
                finding = _record_finding(rule, decision, site)
                if finding:
                    hits.append(finding)
    return hits


def _import_hits(subdir: str) -> list[str]:
    """Resolved import names that land in a package the rule forbids for that layer."""
    rule, packages = IMPORT_RULES[subdir]
    hits: list[str] = []
    for decision in _decisions(subdir):
        for name in decision.imports:
            if _forbidden_hit(name, packages):
                hits.append(f"{rule}: {_module_name(decision)} resolves {name}")
    return hits


def _connection_hits(subdir: str) -> list[str]:
    """A connection by a layer that owns no store, unless a record covers it."""
    hits: list[str] = []
    for decision in _decisions(subdir):
        for site in _call_sites(decision, CONNECT_TARGETS):
            finding = _record_finding(CONNECTION_RULE, decision, site)
            if finding:
                hits.append(finding)
    return hits


def _rag_access_hits() -> list[str]:
    """A call that opens the RAG store must belong to the module a record names."""
    hits: list[str] = []
    for decision in _decisions("agent"):
        for site in _call_sites(decision, HELPER_TARGETS):
            if _store_of(site) == "rag":
                finding = _record_finding(RAG_ACCESS_RULE, decision, site)
                if finding:
                    hits.append(finding)
    return hits


def _report(label: str, hits: list[str]) -> str:
    return f"{label}:\n" + "\n".join(f"  {hit}" for hit in hits)


class TestMdqRagBoundary:
    def test_mdq_layer_has_no_rag_sqlite_references(self) -> None:
        """mcp_servers/mdq must not import RAG or reach the RAG store, from the tree."""
        hits = _import_hits("mcp_servers/mdq") + _store_hits("mcp_servers/mdq")
        assert not hits, _report("MDQ boundary violations", hits)

    def test_rag_pipeline_layer_has_no_mdq_sqlite_references(self) -> None:
        """mcp_servers/rag_pipeline must not import MDQ or reach the MDQ store."""
        hits = _import_hits("mcp_servers/rag_pipeline") + _store_hits(
            "mcp_servers/rag_pipeline"
        )
        assert not hits, _report("RAG pipeline boundary violations", hits)

    def test_agent_layer_rag_sqlite_access_only_in_maintenance_service(self) -> None:
        """A call that opens the RAG store must belong to the module a record names."""
        hits = _rag_access_hits()
        assert not hits, _report(
            "Agent RAG access outside the maintenance service", hits
        )

    def test_agent_layer_has_no_direct_mdq_sqlite_access(self) -> None:
        """agent/ must not resolve to MDQ and creates no connection.

        Static AST decisions: a connection reached through `importlib` or `getattr` is
        not detected.
        """
        hits = _import_hits("agent") + _connection_hits("agent") + _store_hits("agent")
        assert not hits, _report(
            "Direct MDQ DB/import access found in scripts/agent/", hits
        )

    def test_shared_layer_has_no_direct_mdq_rag_sqlite_access(self) -> None:
        """shared/ creates no connection except under a complete, unexpired record."""
        hits = _connection_hits("shared") + _store_hits("shared")
        assert not hits, _report(
            "Direct MDQ/RAG SQLite access in scripts/shared/ (no exception record)",
            hits,
        )

    def test_alias_import_resolves_to_the_forbidden_package(self) -> None:
        """AC-2: an aliased import resolves to the package, which a substring scan
        could not see."""
        tree = ast.parse("import mcp_servers.mdq as mdq\nfrom mcp_servers import mdq\n")
        assert {"mcp_servers.mdq", "mcp_servers"} <= set(resolve_imports(tree))

    def test_from_import_binding_resolves_to_the_forbidden_package(self) -> None:
        """AC-2: `from sqlite3 import connect` resolves to the bound dotted name."""
        tree = ast.parse("from sqlite3 import connect as open\n")
        assert {"sqlite3", "sqlite3.connect"} <= set(resolve_imports(tree))

    def test_wrapper_connection_call_site_is_resolved(self) -> None:
        """AC-2: a connection created inside a function body through an alias is a site."""
        tree = ast.parse(
            "import sqlite3 as s3\n\n\ndef open_store(path):\n    return s3.connect(path)\n"
        )
        sites = connection_call_sites(tree, CONNECT_TARGETS)
        assert len(sites) == 1 and sites[0].line == 5

    def test_comment_text_does_not_produce_a_violation(self) -> None:
        """AC-2: the call written in a docstring or a comment is text, not a call site."""
        tree = ast.parse(
            '"""sqlite3.connect() would be a violation here."""\n'
            '# sqlite3.connect("rag.sqlite")\n'
        )
        assert connection_call_sites(tree, CONNECT_TARGETS) == ()

    def test_a_local_function_named_connect_is_not_a_call_site(self) -> None:
        """A call that does not resolve through an import binding is not connection."""
        tree = ast.parse("def connect(path):\n    return connect(path)\n")
        assert connection_call_sites(tree, CONNECT_TARGETS) == ()

    def test_exception_records_are_complete(self) -> None:
        """AC-3: no record is missing rule, module, reason, owner, or expiry, and each
        names a scanned module that exists."""
        findings = [_record_problem(record) for record in EXCEPTIONS]
        assert not [finding for finding in findings if finding], findings

    def test_expired_record_fails(self) -> None:
        """AC-3: a lapsed record is an unexplained finding, not a covered exception."""
        expired = ExceptionRecord(
            rule=CONNECTION_RULE,
            module="scripts/shared/mcp_dedup.py",
            reason="past its review date",
            owner="Masao SUGIMOTO",
            expiry=date(2025, 1, 1),
        )
        assert "expired" in _record_problem(expired)

    def test_record_naming_missing_module_fails(self) -> None:
        """AC-3: a record naming a module that no longer exists fails. The stale entry
        the old allowlist carried for `db_migrations.py` (removed in 70391b306) named a
        module the check could not resolve, so a missing module is a finding here."""
        stale = ExceptionRecord(
            rule=CONNECTION_RULE,
            module="scripts/shared/_no_such_module.py",
            reason="shared migration framework",
            owner="Masao SUGIMOTO",
            expiry=date(2027, 2, 28),
        )
        assert "no longer exists" in _record_problem(stale)
