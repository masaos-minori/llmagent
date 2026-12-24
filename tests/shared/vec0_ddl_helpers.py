"""tests/shared/vec0_ddl_helpers.py
Shared vec0 stand-in mechanism for tests that build fixtures from the canonical DDL.

Every fixture that reads the canonical schema text without the sqlite-vec extension replaces
each `CREATE VIRTUAL TABLE ... USING vec0(...)` statement with a plain table, or drops the
statement. The statement pattern lives here; the stand-in column sets stay in each test file,
because each fixture needs a different shape (a KNN probe needs the `k` and `distance` columns,
a dimension probe needs only the BLOB column).

Group 2 captures the statement's terminating semicolon: a stand-in keeps it, because it is what
separates the stand-in from the next statement, while removing a statement removes it too.
"""

from __future__ import annotations

import re

VEC0_STMT_RE = re.compile(
    r"CREATE VIRTUAL TABLE IF NOT EXISTS (\w+) USING vec0\(.*?\n    \)(;?)",
    re.DOTALL,
)


def plainize_vec0(ddl: str, substitutes: dict[str, str]) -> str:
    """Canonical DDL with each vec0 virtual table replaced by its plain stand-in.

    The shape gate compares virtual tables by name only (UNK-01), so a stand-in that keeps the
    DDL's name satisfies the fingerprint without the extension. A vec0 table with no stand-in is
    a fixture bug, so it raises instead of passing the virtual statement through.
    """

    def sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in substitutes:
            raise AssertionError(f"no plain stand-in defined for vec0 table {name!r}")
        return substitutes[name] + match.group(2)

    return VEC0_STMT_RE.sub(sub, ddl)


def strip_vec0(ddl: str) -> str:
    """The DDL text with each vec0 statement removed, including its semicolon."""
    return VEC0_STMT_RE.sub("", ddl)
