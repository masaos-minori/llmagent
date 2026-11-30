"""tests/mcp_servers/mdq/test_mdq_schema_identity.py

The canonical identity is a shape identity: formatting does not change it, a shape change does, and the
execution snapshot carries it as the `mdq_schema` component (REQ-003, REQ-004, AC-3).

The identity value is read from `scripts/shared/mdq_schema.py` (row 19), where it is a module-level
constant computed by `normalize_ddl` (row 2), so the variant identities here are computed through the
same normalization. `tests/shared/test_execution_snapshot.py` (row 10, companion of row 3) pins the
component set and the mismatch naming for an added statement; this file pins formatting stability and the
shape change through a column, and the snapshot behavior those pins do not assert: a formatting-only
difference leaves the snapshot equal. Building snapshots passes the test's own scratch paths, so no
production config or database path is read.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from shared import mdq_schema
from shared.execution_snapshot import (
    COMPONENT_KEYS,
    build_execution_snapshot,
    mismatching_components,
    snapshots_equal,
)
from shared.schema_fingerprint import normalize_ddl

pytestmark = pytest.mark.contract


def _identity(ddl: str) -> str:
    """The identity of `ddl` through the same normalization the canonical constant is computed from."""
    return hashlib.sha256(normalize_ddl(ddl).encode("utf-8")).hexdigest()


def _format_variant(statements: tuple[str, ...]) -> str:
    """The same statements with comment lines, extra blank lines, and a different separator.

    The statements themselves are unchanged, so any difference in the identity can only be formatting.
    """
    return " ;\n".join(
        "-- formatting only\n" + statement.strip() + "\n\n" for statement in statements
    )


def _column_variant(statements: tuple[str, ...]) -> str:
    """A copy of the statements with one added column on the `documents` statement (AC-2)."""
    changed = tuple(
        statement.replace(
            "indexed_at REAL NOT NULL", "indexed_at REAL NOT NULL, extra_column TEXT"
        )
        if "documents" in statement
        else statement
        for statement in statements
    )
    return ";\n".join(changed) + ";"


def _snapshot(tmp_path: Path) -> dict[str, str]:
    """The snapshot built from the test's own scratch paths rather than the deployed defaults."""
    return build_execution_snapshot(
        deployed_rev_path=tmp_path / "deployed_rev.json",
        config_dir=tmp_path,
        db_paths=None,
    )


class TestIdentityStability:
    """REQ-003: the identity is the shape of the single canonical source, not its formatting."""

    def test_the_constant_is_the_identity_of_the_canonical_text(self) -> None:
        """The published value is the hash of the normalized canonical text, so the pin is the same path."""
        assert _identity(mdq_schema.MDQ_CANONICAL_DDL) == mdq_schema.mdq_schema_id

    def test_identity_is_64_character_hex(self) -> None:
        """Consistent with the other hash components."""
        assert len(mdq_schema.mdq_schema_id) == 64
        assert all(c in "0123456789abcdef" for c in mdq_schema.mdq_schema_id)

    def test_formatting_variant_keeps_the_identity(self) -> None:
        """Whitespace, comments, and line breaks are not part of the shape (AC-2)."""
        assert _identity(_format_variant(mdq_schema.MDQ_CREATE_STATEMENTS)) == (
            mdq_schema.mdq_schema_id
        )

    def test_shape_change_changes_the_identity(self) -> None:
        """One added column is a shape change, so the identity moves (AC-2)."""
        variant = _column_variant(mdq_schema.MDQ_CREATE_STATEMENTS)
        assert _identity(variant) != mdq_schema.mdq_schema_id
        assert normalize_ddl(variant) != normalize_ddl(mdq_schema.MDQ_CANONICAL_DDL)

    def test_trigger_definitions_are_part_of_the_identity(self) -> None:
        """The trigger statements are in the canonical text, so a body change moves the identity."""
        changed = tuple(
            statement.replace("rowid = old.rowid", "rowid = old.rowid + 1")
            if "CREATE TRIGGER" in statement
            else statement
            for statement in mdq_schema.MDQ_CREATE_STATEMENTS
        )
        assert _identity(";\n".join(changed) + ";") != mdq_schema.mdq_schema_id


class TestSnapshotComponent:
    """REQ-004, AC-3: the snapshot carries the identity and changes when the shape changes."""

    def test_component_key_carries_the_identity(self, tmp_path: Path) -> None:
        """The component is the shared module's value, read without opening a connection."""
        assert "mdq_schema" in COMPONENT_KEYS
        assert _snapshot(tmp_path)["mdq_schema"] == mdq_schema.mdq_schema_id

    def test_formatting_only_difference_does_not_flag_the_component(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The builder reads the same shape identity, so formatting leaves the snapshot equal."""
        base = _snapshot(tmp_path)
        variant = _identity(_format_variant(mdq_schema.MDQ_CREATE_STATEMENTS))
        monkeypatch.setattr(mdq_schema, "mdq_schema_id", variant)
        other = _snapshot(tmp_path)
        assert other["mdq_schema"] == mdq_schema.mdq_schema_id
        assert mismatching_components(base, other) == []

    def test_shape_change_flags_only_the_component(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A canonical shape change is the only difference, so only `mdq_schema` is named."""
        base = _snapshot(tmp_path)
        variant = _identity(_column_variant(mdq_schema.MDQ_CREATE_STATEMENTS))
        monkeypatch.setattr(mdq_schema, "mdq_schema_id", variant)
        other = _snapshot(tmp_path)
        assert other["mdq_schema"] == variant
        assert mismatching_components(base, other) == ["mdq_schema"]
        assert not snapshots_equal(base, other)
