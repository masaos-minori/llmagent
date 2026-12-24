"""tests/db/test_db_config.py

Regression coverage for the workflow_db_path configuration contract
(adrchk019 REQ-003 / REQ-004):
- the repository ``config/agent.toml`` carries the ``workflow_db_path`` key
- ``build_db_config()`` resolves the mapping the owning process supplies, including
  that key, and rejects a malformed one; it reads no configuration file itself
- ``build_db_config()`` populates ``embedding_dims`` from ``shared.vector_validation.get_embedding_dims()``
  and ignores a supplied key of that name; ``DbConfig`` rejects a dimension below 1
- ``scripts/db/config.py`` contains exactly one ``"/opt/llm/db/workflow.sqlite"``
  literal: the ``DbConfig`` field default
- ``CapacityThresholds`` field defaults, unit-suffixed key parsing, the unconfigured
  (``None``) metric, and rejection of a severity-direction violation
"""

from __future__ import annotations

import os
import re
import tomllib
from dataclasses import fields
from pathlib import Path

import pytest
from db.config import (
    CAPACITY_STORE_PATH_KEYS,
    DEFAULT_SQLITE_BUSY_TIMEOUT_MS,
    DEFAULT_SQLITE_TIMEOUT,
    CapacityThresholds,
    DbConfig,
    build_capacity_thresholds,
    build_db_config,
)
from shared.vector_validation import get_embedding_dims

_REPO_ROOT = Path(__file__).resolve().parents[2]

_AGENT_TOML = _REPO_ROOT / "config" / "agent.toml"

_CONFIG_PY = _REPO_ROOT / "scripts" / "db" / "config.py"

_WORKFLOW_LITERAL = '"/opt/llm/db/workflow.sqlite"'


def _mapping(root: Path) -> dict:
    """A supplied mapping shaped like the file the owning process loads."""
    return {
        "rag_db_path": str(root / "rag.sqlite"),
        "session_db_path": str(root / "session.sqlite"),
        "workflow_db_path": str(root / "workflow.sqlite"),
        "sqlite_vec_so": str(root / "vec0.so"),
    }


class TestSessionVectorEnabledConfig:
    """`session_vector_enabled` is the typed owner of the session vector schema mode."""

    def test_default_is_enabled(self, tmp_path: Path) -> None:
        assert build_db_config(_mapping(tmp_path)).session_vector_enabled is True

    def test_explicit_false_is_parsed(self, tmp_path: Path) -> None:
        supplied = {**_mapping(tmp_path), "session_vector_enabled": False}
        assert build_db_config(supplied).session_vector_enabled is False

    @pytest.mark.parametrize("bad", ["yes", "true", 1, 0, 1.0])
    def test_non_boolean_is_rejected(self, tmp_path: Path, bad: object) -> None:
        supplied = {**_mapping(tmp_path), "session_vector_enabled": bad}
        with pytest.raises(ValueError, match="session_vector_enabled"):
            build_db_config(supplied)

    def test_repo_config_carries_the_key_enabled(self) -> None:
        repo_cfg = tomllib.loads(_AGENT_TOML.read_text(encoding="utf-8"))
        assert repo_cfg["session_vector_enabled"] is True


class TestEmbeddingDimsConfig:
    """`embedding_dims` is the store constant, populated by the builder, never configured."""

    def test_build_db_config_populates_the_store_constant(self, tmp_path: Path) -> None:
        assert (
            build_db_config(_mapping(tmp_path)).embedding_dims == get_embedding_dims()
        )

    def test_a_supplied_key_does_not_override_the_constant(
        self, tmp_path: Path
    ) -> None:
        """A mapping entry is ignored: the DB-side dimension has no configuration owner."""
        supplied = {**_mapping(tmp_path), "embedding_dims": 768}
        assert build_db_config(supplied).embedding_dims == get_embedding_dims()

    def test_dimension_below_one_is_rejected(self, tmp_path: Path) -> None:
        with pytest.raises(
            ValueError, match=re.escape("embedding_dims must be >= 1, got 0")
        ):
            DbConfig(
                rag_db_path=str(tmp_path / "rag.sqlite"),
                session_db_path=str(tmp_path / "session.sqlite"),
                embedding_dims=0,
            )


class TestWorkflowDbPathConfig:
    def test_repo_config_carries_the_workflow_path_key(self) -> None:
        repo_cfg = tomllib.loads(_AGENT_TOML.read_text(encoding="utf-8"))
        assert "workflow_db_path" in repo_cfg

    def test_build_db_config_resolves_the_supplied_mapping(
        self, tmp_path: Path
    ) -> None:
        supplied = _mapping(tmp_path)
        cfg = build_db_config(supplied)
        assert cfg.workflow_db_path == supplied["workflow_db_path"]
        assert cfg.rag_db_path == supplied["rag_db_path"]
        assert cfg.session_db_path == supplied["session_db_path"]

    def test_missing_workflow_key_falls_back_to_the_field_default(
        self, tmp_path: Path
    ) -> None:
        supplied = _mapping(tmp_path)
        del supplied["workflow_db_path"]
        cfg = build_db_config(supplied)
        # conftest.py redirects the default "/opt/llm/db/workflow.sqlite" into the
        # isolation root, so what is asserted here is that the field default is the
        # value used when the mapping does not carry the key.
        isolation_root = os.environ["LLMAGENT_TEST_ROOT"]
        assert cfg.workflow_db_path == f"{isolation_root}/db/workflow.sqlite"

    def test_non_integer_sqlite_timeout_is_rejected(self, tmp_path: Path) -> None:
        supplied = _mapping(tmp_path)
        supplied["sqlite_timeout"] = "30"
        with pytest.raises(ValueError, match="sqlite_timeout"):
            build_db_config(supplied)

    def test_empty_vec_so_is_rejected_naming_the_key(self, tmp_path: Path) -> None:
        supplied = _mapping(tmp_path)
        supplied["sqlite_vec_so"] = ""
        with pytest.raises(ValueError, match="sqlite_vec_so"):
            build_db_config(supplied)

    def test_the_connection_defaults_come_from_the_module_constants(
        self, tmp_path: Path
    ) -> None:
        """The two db-layer constants are the single source for both connection knobs."""
        cfg = build_db_config(_mapping(tmp_path))
        assert cfg.sqlite_timeout == DEFAULT_SQLITE_TIMEOUT
        assert cfg.sqlite_busy_timeout_ms == DEFAULT_SQLITE_BUSY_TIMEOUT_MS
        direct = DbConfig(
            rag_db_path=str(tmp_path / "rag.sqlite"),
            session_db_path=str(tmp_path / "session.sqlite"),
        )
        assert direct.sqlite_timeout == DEFAULT_SQLITE_TIMEOUT
        assert direct.sqlite_busy_timeout_ms == DEFAULT_SQLITE_BUSY_TIMEOUT_MS

    def test_single_default_literal(self) -> None:
        assert _CONFIG_PY.read_text(encoding="utf-8").count(_WORKFLOW_LITERAL) == 1


class TestCapacityThresholds:
    """Threshold parsing, the unconfigured default, and the direction rule (REQ-002, REQ-003)."""

    def test_every_field_is_unconfigured_by_default(self) -> None:
        # The numeric values are unconfirmed (UNK-01), so nothing is shipped as a default:
        # an unconfigured metric assigns no level.
        thresholds = CapacityThresholds()
        for field in fields(CapacityThresholds):
            assert getattr(thresholds, field.name) is None

    def test_unit_suffixed_keys_are_read_from_the_supplied_table(self) -> None:
        table = {
            "db_size_warning_mb": 256,
            "db_size_critical_mb": 1024,
            "free_disk_warning_mb": 512,
            "free_disk_critical_mb": 128,
            "retention_lag_warning_seconds": 86400.0,
            "retention_lag_critical_seconds": 604800.0,
        }
        thresholds = build_capacity_thresholds(table)
        assert thresholds.db_size_warning_mb == 256
        assert thresholds.db_size_critical_mb == 1024
        assert thresholds.free_disk_warning_mb == 512
        assert thresholds.retention_lag_critical_seconds == 604800.0

    def test_an_omitted_key_resolves_to_none(self) -> None:
        thresholds = build_capacity_thresholds({"db_size_critical_mb": 1024})
        assert thresholds.db_size_warning_mb is None
        assert thresholds.db_size_critical_mb == 1024
        assert thresholds.backup_age_warning_days is None

    def test_wrong_type_is_rejected_naming_the_key(self) -> None:
        with pytest.raises(ValueError, match="db_size_critical_mb"):
            build_capacity_thresholds({"db_size_critical_mb": "1024"})

    def test_high_water_pair_with_warning_above_critical_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="severity direction"):
            build_capacity_thresholds(
                {"wal_size_warning_mb": 256, "wal_size_critical_mb": 64}
            )

    def test_free_disk_pair_with_warning_below_critical_is_rejected(self) -> None:
        # Less free space is worse, so free disk warns above critical.
        with pytest.raises(ValueError, match="severity direction"):
            build_capacity_thresholds(
                {"free_disk_warning_mb": 128, "free_disk_critical_mb": 512}
            )

    def test_no_capacity_field_uses_the_db_path_suffix(self) -> None:
        # The docs checker derives the SQLite database count from `DbConfig` fields matching
        # `*_db_path`; capacity fields must not match that pattern.
        for field in fields(CapacityThresholds):
            assert not field.name.endswith("_db_path")

    def test_store_to_path_map_names_the_five_stores(self) -> None:
        assert set(CAPACITY_STORE_PATH_KEYS) == {
            "session",
            "workflow",
            "rag",
            "mcp_dedup",
            "mdq",
        }
        assert CAPACITY_STORE_PATH_KEYS["session"] == "session_db_path"
        assert CAPACITY_STORE_PATH_KEYS["mdq"] == "db_path"


@pytest.mark.parametrize("key", ["rag_db_path", "session_db_path"])
def test_non_string_database_path_names_the_key(tmp_path: Path, key: str) -> None:
    supplied = {"sqlite_vec_so": str(tmp_path / "vec0.so"), key: 7}

    with pytest.raises(ValueError, match=key):
        build_db_config(supplied)
