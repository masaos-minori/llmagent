"""tests/rag/test_removed_rag_config_fields.py

Removal guard for piprev009 (the SQLite default-conflict plan): pins the four
durable claims the plan leaves behind, citing REQ-007 (no embedding fields in
the RagConfig protocol, RagConfigImpl, or RagPipelineConfig), REQ-008 (the
ingester contract excludes both embedding keys), REQ-014 (this module is the
maintained guard), and AC-1/AC-5 (no rag-side connection defaults, no
packaged sqlite-vec path in production sources).

Scan-scope decision (REQ-014): the vec-path scan covers `scripts` and `tools`
only, never `tests`, because test fixtures legitimately carry test-owned
pseudo-paths while production sources must not state a packaged extension path.
"""

import inspect
import re
from pathlib import Path

import pytest
import rag.config_resolution as config_resolution  # noqa: F401 — module-level import proves the resolver stays reachable (REQ-014)
from mcp_servers.rag_pipeline.rag_pipeline_models import RagPipelineConfig
from rag.db_connection import RagDatabaseConnection
from rag.models_data import RagConfigImpl
from shared.types import RagConfig

from tools._contract_manifests import CONFIG_DTO_CONTRACTS

pytestmark = pytest.mark.contract

REPO_ROOT = Path(__file__).resolve().parents[2]
ROOTS = ("scripts", "tools")
VECT_EXTENSION_FRAGMENT = "vec0" + ".so"
EMBEDDING_KEYS = ("embed_retry", "embed_workers")


class TestNoEmbeddingFieldsInConfigDeclarations:
    """REQ-007/AC-5: the three config declarations carry no embedding field."""

    def test_rag_config_impl_has_no_embedding_fields(self) -> None:
        for key in EMBEDDING_KEYS:
            assert key not in RagConfigImpl.__dataclass_fields__

    def test_rag_config_protocol_has_no_embedding_fields(self) -> None:
        for key in EMBEDDING_KEYS:
            assert key not in RagConfig.__annotations__

    def test_rag_pipeline_config_has_no_embedding_fields(self) -> None:
        for key in EMBEDDING_KEYS:
            assert key not in RagPipelineConfig.__dataclass_fields__


class TestIngesterContractExclusion:
    """REQ-008/AC-5: the ingester contract names both keys as exclusions."""

    def test_ingester_contract_excludes_both_embedding_keys(self) -> None:
        contracts = [
            c for c in CONFIG_DTO_CONTRACTS if c.config_file == "config/ingester.toml"
        ]
        assert len(contracts) == 1
        for key in EMBEDDING_KEYS:
            assert key in contracts[0].excluded_keys


class TestNoRagSideConnectionDefaults:
    """REQ-006/AC-1: the connection knobs carry no rag-side default value."""

    def test_rag_database_connection_knobs_have_no_defaults(self) -> None:
        params = inspect.signature(RagDatabaseConnection.__init__).parameters
        for name in ("sqlite_vec_so", "sqlite_timeout", "sqlite_busy_timeout_ms"):
            assert params[name].default is None


class TestNoPackagedVecPathInProductionSources:
    """REQ-002/REQ-006/AC-1: scripts/ and tools/ state no packaged vec path."""

    @pytest.mark.repo_scan
    def test_no_packaged_sqlite_vec_path_in_scripts_or_tools(self) -> None:
        pattern = re.compile(re.escape(VECT_EXTENSION_FRAGMENT))
        offenders: list[str] = []
        for root in ROOTS:
            for path in sorted((REPO_ROOT / root).rglob("*.py")):
                lineno = next(
                    (
                        n
                        for n, line in enumerate(
                            path.read_text(encoding="utf-8").splitlines(), start=1
                        )
                        if pattern.search(line)
                    ),
                    None,
                )
                if lineno is not None:
                    offenders.append(f"{path.relative_to(REPO_ROOT)}:{lineno}")
        assert offenders == [], offenders
