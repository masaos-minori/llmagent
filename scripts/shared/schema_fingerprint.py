"""scripts/shared/schema_fingerprint.py — Shared schema shape validator.

Derives a structural fingerprint (tables, views, columns, indexes with partial
predicates, table-level constraints, foreign keys, triggers) from canonical DDL
text applied to a fresh in-memory database and compares it against a target
connection. Any deviation raises RuntimeError naming the first differing object,
and every refusal message carries the archive-and-recreate guidance: automatic
migration and version stamping are not supported. Callers pass the canonical DDL
text of their own database (`db.schema_sql` accessors, `schema.sql`, or module
constants), so this module knows no database path.

Normalization is what makes the comparison shape-only: whitespace runs collapse, comments,
the `IF NOT EXISTS` clause, and the statement separator are removed, and spacing next to
punctuation is formatting rather than shape, so the same definition written differently
compares equal (AC-2).

Virtual tables are compared by definition text when the module is FTS5, whose
statement is readable from `sqlite_master` without loading anything: an FTS5 entry
carries the normalized statement, so a plain table named `chunks_fts` or a drifted
tokenizer, column list, or option is refused (REQ-001). Every other module (`vec0`)
needs an extension this module must not load, so its tables stay compared by name
only: the base name is required to exist, its shape is not compared, and its shadow
tables are omitted (UNK-01). The accepted limitation is that a name under a virtual
base's prefix (for example `chunks_vec_backup`) cannot be told apart from a shadow
table and is omitted too. Triggers are unaffected: SQLite resolves a trigger body at
execution time, so a trigger that references a virtual table is created identically
on both sides.

Imports only the standard library so shared-is-leaf stays KEPT.

`assert_matches` is the comparison entry point. `build_fingerprint(conn)` and
`expected_fingerprint(canonical_ddl)` are directly comparable only for DDL that
declares no virtual table; for the others the name-only treatment lives in the
comparison, so compare through `assert_matches`."""

import re
import sqlite3
from sqlite3 import Connection
from typing import NamedTuple

_COMMENT_RE = re.compile(r"--[^\n]*")
_WS_RE = re.compile(r"\s+")
# Spacing next to punctuation is formatting, not shape: `fts5(content` and
# `fts5( content` are the same definition, `content,` and `content ,` are the same
# column list, and `...);` and `...) ;` are the same statement. Without this, a store
# created from the same definition written with different spacing is refused, which
# AC-2 requires to compare equal. Spacing that separates word tokens stays a single space.
_PUNCT_SPACE_RE = re.compile(r"\s*([(),;])\s*")
_CONSTRAINT_RE = re.compile(r"\b(unique|check|primary key)\s*\(")
_INDEX_WHERE_RE = re.compile(r"\bWHERE\s+(.*)$", re.IGNORECASE | re.DOTALL)
_VIRTUAL_TABLE_RE = re.compile(
    r"^\s*create\s+virtual\s+table\s+(?:if\s+not\s+exists\s+)?(\w+)",
    re.IGNORECASE | re.DOTALL,
)
# SQLite records the stored statement without `IF NOT EXISTS`, so the clause has to
# leave the normalization for the canonical declaration text to equal the stored text.
_IF_NOT_EXISTS_RE = re.compile(r"\s+if\s+not\s+exists\b", re.IGNORECASE)
# The module a virtual table belongs to is part of its statement text, so FTS5 is
# recognized by `USING fts5(` and compared by text while every other module stays
# name-only (UNK-01).
_FTS5_STATEMENT_RE = re.compile(r"\busing\s+fts5\s*\(", re.IGNORECASE)

# Refusal guidance every message carries (ADR-020: the operator archives and
# recreates; nothing is migrated, stamped, or repaired automatically).
REFUSAL_MESSAGE = (
    "The database does not match the current schema. Automatic migration and "
    "version stamping are not supported. Stop the service, archive the existing "
    "database if required, remove or rename it, and create a new database using "
    "the current schema."
)


class TableEntry(NamedTuple):
    """Shape of one table or view.

    A virtual entry keeps its shape slots empty; an FTS5 entry carries the normalized
    definition text in `columns_or_definition` instead of columns (REQ-001). The slot
    order is persisted through the audit store's fingerprint hash.
    """

    name: str
    columns_or_definition: tuple[object, ...] | str
    indexes: tuple[object, ...]
    constraints: tuple[str, ...]
    foreign_keys: tuple[tuple[str, ...], ...]
    triggers: tuple[tuple[str, str], ...]


# Label used in refusal messages and the entry field it compares
_COMPARED_PARTS: tuple[tuple[str, str], ...] = (
    ("columns", "columns_or_definition"),
    ("indexes", "indexes"),
    ("table-level constraints", "constraints"),
    ("foreign keys", "foreign_keys"),
    ("triggers", "triggers"),
)

Fingerprint = tuple[TableEntry, ...]


def _normalize_ddl(sql: str) -> str:
    """Normalize DDL text so the same shape compares equal across formatting."""
    collapsed = _PUNCT_SPACE_RE.sub(
        lambda match: match.group(1),
        _WS_RE.sub(" ", _COMMENT_RE.sub("", _IF_NOT_EXISTS_RE.sub("", sql))),
    )
    # The statement separator is punctuation, not shape: `...);` and `...)` normalize
    # to the same text, so the canonical text and the stored text compare equal.
    return collapsed.strip().rstrip(";").lower()


def normalize_ddl(sql: str) -> str:
    """Public form of the normalization, shared with the schema identity hash.

    `shared/mdq_schema.py` hashes this text, so the identity value and the stored
    shape comparison agree on what "the same schema" means (plan mdqmcp006 row 19).
    """
    return _normalize_ddl(sql)


def _split_statements(script: str) -> list[str]:
    """Split a DDL script into statements with SQLite's own tokenizer.

    Statement boundaries are found with `sqlite3.complete_statement` rather than
    a regular expression, so the semicolons inside a trigger body, a string
    literal, or a comment do not split a statement.
    """
    found: list[str] = []
    rest = script
    while True:
        rest = rest.lstrip()
        if not rest:
            return found
        end = rest.find(";")
        while end != -1 and not sqlite3.complete_statement(rest[: end + 1]):
            end = rest.find(";", end + 1)
        if end == -1:
            if rest.strip():
                found.append(rest.strip())
            return found
        found.append(rest[: end + 1])
        rest = rest[end + 1 :]


def _strip_virtual_statements(
    script: str,
) -> tuple[str, tuple[tuple[str, str], ...]]:
    """Return (script without virtual table statements, virtual bases).

    The virtual statements are removed so the remaining DDL applies to a plain
    in-memory database without loading any extension. Each base is returned as
    (name, definition text): an FTS5 statement carries its normalized text, which is
    the shape compared under REQ-001, and every other module carries an empty text,
    the name-only marker.
    """
    virtual: list[tuple[str, str]] = []
    kept: list[str] = []
    for statement in _split_statements(script):
        match = _VIRTUAL_TABLE_RE.match(_normalize_ddl(statement))
        if match:
            virtual.append((match.group(1), _fts5_definition(statement)))
        else:
            kept.append(statement)
    return "\n".join(kept), tuple(virtual)


def _fts5_definition(statement: str) -> str:
    """Return the normalized definition text an FTS5 statement carries, else an empty marker.

    The text is the shape compared for an FTS5 entry (REQ-001); every other module
    contributes the name only, because its shape cannot be read without the extension.
    """
    return _normalize_ddl(statement) if _FTS5_STATEMENT_RE.search(statement) else ""


def _table_level_constraints(ddl: str) -> tuple[str, ...]:
    """Extract normalized table-level UNIQUE/PRIMARY KEY/CHECK clauses from DDL text."""
    norm = _normalize_ddl(ddl)
    found: list[str] = []
    for match in _CONSTRAINT_RE.finditer(norm):
        depth = 0
        for i in range(match.end() - 1, len(norm)):
            if norm[i] == "(":
                depth += 1
            elif norm[i] == ")":
                depth -= 1
                if depth == 0:
                    found.append(norm[match.start() : i + 1])
                    break
    return tuple(sorted(found))


def _columns(
    conn: Connection, table: str
) -> tuple[tuple[str, str, int, object, int], ...]:
    """Return (name, type.lower(), notnull, dflt_value, pk) per column."""
    rows = conn.execute(f'PRAGMA table_info("{table}")')  # nosec B608 — table name read from sqlite_master
    return tuple(
        (str(r[1]), str(r[2]).lower(), int(r[3]), r[4], int(r[5])) for r in rows
    )


def _indexes(conn: Connection, table: str) -> tuple[object, ...]:
    """Return (name, unique, partial, key_columns, predicate) per index on the table.

    predicate is the normalized trailing WHERE clause of the index's own DDL,
    or None for non-partial indexes.
    """
    found: list[tuple[str, int, int, tuple[tuple[int, int, str], ...], str | None]] = []
    for row in conn.execute(f'PRAGMA index_list("{table}")'):  # nosec B608 — table name read from sqlite_master
        name = str(row[1])
        keys = tuple(
            (int(k[0]), int(k[1]), str(k[2] or ""))
            for k in conn.execute(f'PRAGMA index_info("{name}")')  # nosec B608 — index name read from index_list
        )
        ddl = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='index' AND name=?", (name,)
        ).fetchone()
        predicate: str | None = None
        match = _INDEX_WHERE_RE.search(str(ddl[0] or "")) if ddl else None
        if match:
            predicate = _normalize_ddl(match.group(1))
        found.append((name, int(row[2]), int(row[4]), keys, predicate))
    return tuple(sorted(found, key=lambda item: str(item[0])))


def _foreign_keys(conn: Connection, table: str) -> tuple[tuple[str, ...], ...]:
    """Return normalized PRAGMA foreign_key_list rows for the table."""
    rows = conn.execute(f'PRAGMA foreign_key_list("{table}")')  # nosec B608 — table name read from sqlite_master
    return tuple(
        sorted(tuple("" if v is None else str(v) for v in row) for row in rows)
    )


def _triggers(conn: Connection, table: str) -> tuple[tuple[str, str], ...]:
    """Return (name, normalized sql) per trigger on the table.

    Triggers come from sqlite_master rows: PRAGMA trigger_list is not a valid
    SQLite pragma and unknown pragmas silently return an empty result.
    """
    rows = conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='trigger' AND tbl_name=?",
        (table,),
    )
    return tuple(sorted((str(r[0]), _normalize_ddl(str(r[1] or ""))) for r in rows))


def _is_name_only(entry: TableEntry) -> bool:
    """Return True when an entry is compared as a virtual table marker.

    The test is that it has no index, constraint, foreign key, or trigger; the
    `columns_or_definition` slot is not read, so it may hold the normalized FTS5
    statement, which is the shape compared for an FTS5 entry.
    """
    return not (
        entry.indexes or entry.constraints or entry.foreign_keys or entry.triggers
    )


def _name_only_names(expected: Fingerprint) -> frozenset[str]:
    """Return the names the fingerprint requires by name only (canonical virtual bases)."""
    return frozenset(entry.name for entry in expected if _is_name_only(entry))


def _drop_shadow_tables(actual: Fingerprint, virtual: frozenset[str]) -> Fingerprint:
    """Return the live entries without the shadow tables of the canonical virtual tables.

    Shadow table names are `{base}_...` and their layout is a module implementation
    detail, so they are omitted from the comparison (UNK-01).
    """
    prefixes = tuple(f"{name}_" for name in virtual)
    return tuple(entry for entry in actual if not entry.name.startswith(prefixes))


def _virtual_entry(name: str, definition: str = "") -> TableEntry:
    """Return the entry a virtual base is compared by: its name and its definition text.

    An FTS5 base carries the normalized statement as its shape (REQ-001); any other
    module contributes the name alone, because its shape cannot be read without the
    extension module.
    """
    return TableEntry(name, definition, (), (), (), ())


def apply_ddl_in_memory(canonical_ddl: str) -> Connection:
    """Apply canonical DDL text to a fresh in-memory database.

    Virtual table statements are stripped first (see `_strip_virtual_statements`),
    so no extension is loaded and the caller closes the returned connection.
    """
    conn = sqlite3.connect(":memory:")
    conn.executescript(_strip_virtual_statements(canonical_ddl)[0])
    return conn


def build_fingerprint(conn: Connection) -> Fingerprint:
    """Derive the structural fingerprint of conn: tables, views, columns, indexes
    (with partial predicates), table-level constraints, foreign keys, and
    triggers-if-any.

    A live virtual table (its sqlite_master sql starts with CREATE VIRTUAL TABLE) is
    recorded by its normalized definition text when the module is FTS5, and by name
    only for every other module: reading a virtual table's PRAGMA shape requires the
    module that defines it, which this module never loads and the caller may not
    have loaded. Shadow tables are returned as-is; omitting them is the
    comparison's job in `_raise_first_difference`.
    """
    objects = [
        (str(r[0]), str(r[1]))
        for r in conn.execute(
            "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view')"
            " AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    entries: list[TableEntry] = []
    for name, _obj_type in objects:
        ddl = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type IN ('table', 'view') AND name=?",
            (name,),
        ).fetchone()
        sql = str(ddl[0] or "")
        if _VIRTUAL_TABLE_RE.match(_normalize_ddl(sql)):
            entries.append(_virtual_entry(name, _fts5_definition(sql)))
            continue
        entries.append(
            TableEntry(
                name,
                _columns(conn, name),
                _indexes(conn, name),
                _table_level_constraints(sql),
                _foreign_keys(conn, name),
                _triggers(conn, name),
            )
        )
    return tuple(entries)


def expected_fingerprint(canonical_ddl: str) -> Fingerprint:
    """Build the canonical fingerprint from a fresh in-memory apply of canonical DDL.

    Virtual bases declared by the DDL contribute marker entries: an FTS5 base carries
    its normalized statement text, which is the definition compared under REQ-001,
    and any other module contributes its name only, because its shape cannot be read
    without the extension module (UNK-01).
    """
    conn = apply_ddl_in_memory(canonical_ddl)
    try:
        entries = list(build_fingerprint(conn))
    finally:
        conn.close()
    virtual = _strip_virtual_statements(canonical_ddl)[1]
    entries.extend(_virtual_entry(name, definition) for name, definition in virtual)
    return tuple(sorted(entries, key=lambda entry: entry.name))


def _raise_first_difference(
    expected: Fingerprint, actual: Fingerprint, label: str
) -> None:
    """Raise RuntimeError naming the first differing table/column/index/constraint.

    The refusal guidance is part of every message so an operator never sees a diff
    without the archive-and-recreate instruction. Only schema structure is quoted,
    never row content.
    """
    virtual = _name_only_names(expected)
    exp = {entry.name: entry for entry in expected}
    act = {entry.name: entry for entry in _drop_shadow_tables(actual, virtual)}
    if missing := set(exp) - set(act):
        raise RuntimeError(
            f"{label}: missing table '{min(missing)}' defined by the canonical "
            f"schema — {REFUSAL_MESSAGE}"
        )
    if unexpected := set(act) - set(exp):
        raise RuntimeError(
            f"{label}: unexpected table '{min(unexpected)}' not defined by the "
            f"canonical schema — {REFUSAL_MESSAGE}"
        )
    for name, exp_entry in exp.items():
        act_entry = act[name]
        if _is_name_only(exp_entry):
            # A canonical virtual base compares its definition text when it carries
            # one (REQ-001); a name-only marker still compares nothing but its name.
            expected_shape = exp_entry.columns_or_definition
            found_shape = act_entry.columns_or_definition
            if expected_shape and found_shape != expected_shape:
                raise RuntimeError(
                    f"{label}.{name}: definition differ from the canonical schema — "
                    f"{REFUSAL_MESSAGE} expected {expected_shape!r}, found {found_shape!r}"
                )
            continue  # required by name only: virtual shape and shadows are excluded (UNK-01)
        for part, field in _COMPARED_PARTS:
            expected_value = getattr(exp_entry, field)
            found_value = getattr(act_entry, field)
            if expected_value != found_value:
                raise RuntimeError(
                    f"{label}.{name}: {part} differ from the canonical schema — "
                    f"{REFUSAL_MESSAGE} expected {expected_value!r}, found "
                    f"{found_value!r}"
                )


def assert_matches(
    conn: Connection, canonical_ddl: str, *, label: str = "database"
) -> None:
    """Raise RuntimeError on any deviation from the shape of canonical_ddl.

    Compares expected_fingerprint(canonical_ddl) against build_fingerprint(conn)
    and names the first differing object so operators get an actionable message.
    The database is only inspected: nothing is written, stamped, or repaired.
    """
    _raise_first_difference(
        expected_fingerprint(canonical_ddl), build_fingerprint(conn), label
    )
