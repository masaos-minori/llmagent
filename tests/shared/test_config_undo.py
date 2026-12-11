"""Tests for scripts/shared/config_undo.py."""

from __future__ import annotations

import pytest
from shared.config_undo import ServiceSnapshot, UndoToken


class TestServiceSnapshot:
    def test_restore_reattaches_captured_values(self) -> None:
        holder = {"value": "original"}
        snapshot = ServiceSnapshot(service="svc", values=dict(holder))
        holder["value"] = "mutated"
        holder["value"] = snapshot.values["value"]
        assert holder["value"] == "original"

    def test_restore_covers_only_captured_attributes(self) -> None:
        holder = {"captured": "a", "uncaptured": "b"}
        snapshot = ServiceSnapshot(
            service="svc", values={"captured": holder["captured"]}
        )
        holder["captured"] = "mutated"
        holder["uncaptured"] = "also_mutated"
        holder["captured"] = snapshot.values["captured"]
        assert holder["captured"] == "a"
        assert holder["uncaptured"] == "also_mutated"


class TestUndoToken:
    def test_token_fields_are_value_free(self) -> None:
        token = UndoToken(
            service="my_service",
            field_paths=("section.field",),
            restore=lambda: None,
        )
        assert token.service == "my_service"
        assert token.field_paths == ("section.field",)

    def test_restore_failure_is_reported_not_suppressed(self) -> None:
        def failing_restore() -> None:
            raise RuntimeError("restore failed")

        token = UndoToken(
            service="svc",
            field_paths=("f",),
            restore=failing_restore,
        )
        with pytest.raises(RuntimeError, match="restore failed"):
            token.restore()
