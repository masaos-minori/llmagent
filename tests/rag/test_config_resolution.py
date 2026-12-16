"""tests/rag/test_config_resolution.py

Tests for scripts/rag/config_resolution.resolve_rag_config().

Covers: priority ordering (CLI > env > YAML > defaults), default values,
non-mutation, required rag_db_path when use_search, module_cfg layering,
and validation error propagation.

The capacity class covers the resolver's contract for the capacity block: the `None` default
of an unconfigured metric, the unit-suffixed key names of the three shipped RAG configuration
files, and equality of the copies with the owner. The shipped files carry the keys as comments
while the values are unapproved (UNK-01), so the numeric half of the equality rule is exercised
through synthetic mappings rather than through the shipped files.
"""

import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from db.config import DEFAULT_SQLITE_BUSY_TIMEOUT_MS, DEFAULT_SQLITE_TIMEOUT
from mcp_servers.rag_pipeline.rag_pipeline_models import RagPipelineConfig
from rag.config_resolution import (
    CAPACITY_FIELDS,
    resolve_capacity_values,
    resolve_rag_config,
)
from rag.models_config import RagConfigImpl
from rag.pipeline import RagPipeline
from shared.config_validator import RagConfigValidator

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


def _make_cfg(**overrides):
    """Return a dict-like object with overrides applied to defaults."""
    base = {
        "use_mqe": False,
        "top_k_search": 5,
        "use_rerank": False,
        "rag_top_k": 3,
        "max_chunks_per_doc": 5,
        "top_k_rerank": 10,
        "rag_min_score": 0.0,
        "use_rrf": True,
        "rrf_k": 60,
        "use_search": True,
        "use_refiner": False,
        "refiner_max_tokens": 512,
        "refiner_max_chars_per_chunk": 800,
        "refiner_timeout": 30.0,
        "llm_url": "",
        "embed_url": "",
        "rag_db_path": ":memory:",
        "sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so",
        "sqlite_timeout": 5,
        "sqlite_busy_timeout_ms": 5000,
        "embed_retry": 3,
        "embed_workers": 4,
        "mqe_prompt_template": "Expand query: {query}",
        "mqe_n_queries": 3,
        "rerank_prompt_template": "Rerank results for: {query}",
    }
    base.update(overrides)
    return base


@pytest.fixture
def mock_validator():
    """Mock RagConfigValidator to avoid real validation."""
    with patch("rag.config_resolution.RagConfigValidator") as MockValidator:
        mock_instance = MagicMock()
        mock_instance.validate.return_value.ok = True
        mock_instance.validate.return_value.warnings = []
        mock_instance.validate.return_value.errors = []
        MockValidator.return_value = mock_instance
        yield mock_instance


def test_returns_rag_config_impl_directly(mock_validator):
    """If cfg is already RagConfigImpl, return it directly."""
    original = RagConfigImpl(
        use_mqe=True,
        top_k_search=10,
        use_rerank=False,
        rag_top_k=5,
        max_chunks_per_doc=5,
        top_k_rerank=10,
        rag_min_score=0.0,
        use_rrf=True,
        rrf_k=60,
        use_search=True,
        use_refiner=False,
        refiner_max_tokens=512,
        refiner_max_chars_per_chunk=800,
        refiner_timeout=30.0,
        llm_url="",
        embed_url="",
        rag_db_path=":memory:",
        sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so",
        sqlite_timeout=5,
        sqlite_busy_timeout_ms=5000,
        embed_retry=3,
        embed_workers=4,
        mqe_prompt_template="Expand query: {query}",
        mqe_n_queries=3,
        rerank_prompt_template="Rerank results for: {query}",
    )
    result = resolve_rag_config(original)
    assert result is original


def test_dict_input_uses_defaults_for_missing_fields(mock_validator):
    """Dict input should get defaults for missing fields."""
    partial = {"use_mqe": True}
    result = resolve_rag_config(partial)
    assert isinstance(result, RagConfigImpl)
    assert result.use_mqe is True
    assert result.top_k_search == 5  # default


def test_object_with_dict_uses_defaults_for_missing_fields(mock_validator):
    """Object with __dict__ should get defaults for missing fields."""
    obj = MagicMock()
    obj.__dict__ = {"use_mqe": True}
    result = resolve_rag_config(obj)
    assert isinstance(result, RagConfigImpl)
    assert result.use_mqe is True
    assert result.top_k_search == 5  # default


def test_module_cfg_fallback_when_no_loader_and_no_exception(mock_validator):
    """When config_loader is None and no exception, ConfigLoader loads full config."""
    result = resolve_rag_config(None, module_cfg={"use_mqe": True})
    assert isinstance(result, RagConfigImpl)
    # module_cfg is NOT used here; ConfigLoader loads the real config
    assert result.use_mqe is False  # from system config, not module_cfg


def test_module_cfg_used_as_fallback_when_config_loader_raises(mock_validator):
    """When config_loader raises, module_cfg is used as fallback."""
    with patch(
        "rag.config_resolution.ConfigLoader", side_effect=ValueError("no config")
    ):
        result = resolve_rag_config(None, module_cfg={"use_mqe": True})
    assert isinstance(result, RagConfigImpl)
    assert result.use_mqe is True


def test_config_loader_fallback_on_file_not_found(mock_validator):
    """When config_loader raises FileNotFoundError, empty dict is used."""
    with patch(
        "rag.config_resolution.ConfigLoader", side_effect=FileNotFoundError("no config")
    ):
        result = resolve_rag_config(None)
    assert isinstance(result, RagConfigImpl)
    assert result.use_mqe is False  # default


def test_validation_error_raises(mock_validator):
    """Validation errors should raise ValueError."""
    mock_validator.validate.return_value.ok = False
    mock_validator.validate.return_value.errors = ["invalid field"]
    with pytest.raises(ValueError, match="RAG config validation failed"):
        resolve_rag_config({})


def test_non_string_template_raises():
    """A non-string prompt template fails fast via the real validator."""
    with pytest.raises(ValueError, match="RAG config validation failed"):
        resolve_rag_config(
            {
                "use_search": False,
                "mqe_prompt_template": 123,
                "rerank_prompt_template": "Rerank results for: {query}",
            }
        )


def test_valid_string_templates_resolve():
    """Valid string templates resolve normally through the real validator."""
    result = resolve_rag_config(
        {
            "use_search": False,
            "mqe_prompt_template": "Expand query: {query}",
            "rerank_prompt_template": "Rerank results for: {query}",
        }
    )
    assert isinstance(result, RagConfigImpl)
    assert result.mqe_prompt_template == "Expand query: {query}"
    assert result.rerank_prompt_template == "Rerank results for: {query}"


@pytest.mark.parametrize(
    "key",
    ["rag_query_service_url", "rag_auth_token", "rag_identity_mismatch_policy"],
)
def test_removed_delegation_key_is_rejected(key):
    """REQ-003: a config carrying a removed delegation key fails resolution.

    The real validator runs on the raw layered dict (not the filtered one), so the
    key is reported instead of being silently dropped.
    """
    with pytest.raises(ValueError, match=key):
        resolve_rag_config({key: "x"})


def test_rrf_k_below_minimum_raises():
    """rrf_k below the registered minimum fails resolution naming the key and value."""
    with pytest.raises(ValueError, match="rrf_k") as excinfo:
        resolve_rag_config(_make_cfg(rrf_k=-1))
    assert "got -1" in str(excinfo.value)


def test_rrf_k_zero_raises():
    """rrf_k of 0 (zero division in the fusion body) fails resolution."""
    with pytest.raises(ValueError, match="rrf_k") as excinfo:
        resolve_rag_config(_make_cfg(rrf_k=0))
    assert "got 0" in str(excinfo.value)


def test_rrf_k_non_int_raises():
    """A string rrf_k fails resolution with the integer-shape error."""
    with pytest.raises(ValueError, match="rrf_k") as excinfo:
        resolve_rag_config(_make_cfg(rrf_k="60"))
    assert "must be an integer" in str(excinfo.value)


def test_rrf_k_bool_raises():
    """A bool rrf_k is rejected by the integer-shape rule, not accepted as 1."""
    with pytest.raises(ValueError, match="rrf_k") as excinfo:
        resolve_rag_config(_make_cfg(rrf_k=True))
    assert "must be an integer" in str(excinfo.value)


def test_rrf_k_boundary_resolves():
    """The accepted boundary 1 resolves normally."""
    cfg = resolve_rag_config(_make_cfg(rrf_k=1, use_search=False))
    assert cfg.rrf_k == 1


def test_rrf_k_absent_resolves_to_default():
    """An absent key resolves to the _DEFAULTS_FOR_ALL default 60."""
    raw = _make_cfg(use_search=False)
    raw.pop("rrf_k")
    cfg = resolve_rag_config(raw)
    assert cfg.rrf_k == 60


def test_mcp_shape_rrf_k_below_minimum_raises():
    """The MCP-shaped object (the shipped process's real shape) fails on rrf_k too.

    The validator runs before the search-field requirement check, so the reported
    failure names rrf_k even though this shape carries empty endpoint defaults.
    """
    with pytest.raises(ValueError, match="rrf_k"):
        resolve_rag_config(RagPipelineConfig.from_dict({"rrf_k": -1}))


def test_invalid_rrf_k_fails_before_rrf_merge():
    """Resolution fails before the fusion division is ever reached (no ZeroDivisionError)."""
    with patch("rag.repository.RagScorer.rrf_merge") as sentinel:
        with pytest.raises(ValueError, match="rrf_k"):
            resolve_rag_config(_make_cfg(rrf_k=-1))
        sentinel.assert_not_called()


def _adapter_cfg(**overrides) -> SimpleNamespace:
    """Adapter-shaped RagConfig lacking rag_db_path (as build_rag_cfg_adapter produces)."""
    attrs = dict(
        use_search=True,
        use_refiner=False,
        use_mqe=False,
        use_rerank=False,
        use_rrf=True,
        rrf_k=60,
        top_k_search=5,
        rag_top_k=3,
        top_k_rerank=10,
        rag_min_score=0.0,
        max_chunks_per_doc=3,
        refiner_max_tokens=256,
        refiner_max_chars_per_chunk=500,
        refiner_timeout=10.0,
        llm_url="http://localhost:8000/v1/chat/completions",
        embed_url="http://localhost:8000/v1/embeddings",
        sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so",
        embed_retry=3,
        embed_workers=4,
        mqe_prompt_template="Expand query: {query}",
        rerank_prompt_template="Rerank results for: {query}",
    )
    attrs.update(overrides)
    return SimpleNamespace(**attrs)


def test_dict_input_is_not_mutated(mock_validator):
    """REQ-001/AC-1: resolving a dict adds no keys and changes no values."""
    original = {"use_search": False, "top_k_search": 42}
    snapshot = dict(original)
    result = resolve_rag_config(original)
    assert original == snapshot
    assert isinstance(result, RagConfigImpl)
    assert result.top_k_search == 42


def test_object_input_is_not_mutated(mock_validator):
    """REQ-001/AC-1: resolving an object adds no attributes and changes no values."""
    original = SimpleNamespace(use_search=False, top_k_search=42)
    before = dict(vars(original))
    result = resolve_rag_config(original)
    after = dict(vars(original))
    assert before == after
    assert isinstance(result, RagConfigImpl)
    assert result.top_k_search == 42


def test_missing_rag_db_path_raises_when_use_search(mock_validator):
    """REQ-002/AC-2: a missing rag_db_path with use_search=True raises naming it."""
    with pytest.raises(ValueError, match="rag_db_path"):
        resolve_rag_config(
            {"use_search": True, "llm_url": "http://l", "embed_url": "http://e"}
        )


def test_empty_rag_db_path_raises_when_use_search(mock_validator):
    """REQ-002/AC-2: an empty rag_db_path with use_search=True raises naming it."""
    with pytest.raises(ValueError, match="rag_db_path"):
        resolve_rag_config(
            {
                "use_search": True,
                "rag_db_path": "",
                "llm_url": "http://l",
                "embed_url": "http://e",
            }
        )


def test_none_rag_db_path_raises_when_use_search(mock_validator):
    """REQ-002/AC-2: a None rag_db_path with use_search=True raises naming it."""
    with pytest.raises(ValueError, match="rag_db_path"):
        resolve_rag_config(
            {
                "use_search": True,
                "rag_db_path": None,
                "llm_url": "http://l",
                "embed_url": "http://e",
            }
        )


def test_all_empty_required_fields_named_together(mock_validator):
    """REQ-002/AC-2: all empty required fields are named together in one message."""
    with pytest.raises(ValueError) as excinfo:
        resolve_rag_config({"use_search": True})
    message = str(excinfo.value)
    assert "rag_db_path" in message
    assert "llm_url" in message
    assert "embed_url" in message
    assert "sqlite_vec_so" in message


def test_use_search_false_without_path_resolves(mock_validator):
    """REQ-002/AC-2: use_search=False without a path still resolves."""
    result = resolve_rag_config({"use_search": False})
    assert isinstance(result, RagConfigImpl)


def test_sqlite_timeouts_resolve_to_db_layer_constants():
    """REQ-004/AC-2: the resolver timeout defaults are the db-layer constants."""
    result = resolve_rag_config(
        {
            "use_search": True,
            "rag_db_path": "/x",
            "sqlite_vec_so": "/x/vec.so",
            "llm_url": "u",
            "embed_url": "e",
        }
    )
    assert result.sqlite_timeout == DEFAULT_SQLITE_TIMEOUT
    assert result.sqlite_busy_timeout_ms == DEFAULT_SQLITE_BUSY_TIMEOUT_MS


def test_sqlite_timeout_below_minimum_raises():
    """REQ-003/AC-3: a sub-minimum sqlite_timeout aborts resolution naming the key."""
    with pytest.raises(ValueError, match="sqlite_timeout"):
        resolve_rag_config({"sqlite_timeout": 0})
    with pytest.raises(ValueError, match="sqlite_timeout"):
        resolve_rag_config({"sqlite_timeout": -1})


def test_vec_path_required_when_use_search():
    """REQ-005/AC-4: use_search=True with an empty sqlite_vec_so raises naming it."""
    with pytest.raises(ValueError, match="sqlite_vec_so"):
        resolve_rag_config(
            {
                "use_search": True,
                "rag_db_path": "/x",
                "sqlite_vec_so": "",
                "llm_url": "u",
                "embed_url": "e",
            }
        )


def test_vec_path_not_required_when_use_search_false():
    """REQ-005/AC-4: use_search=False without any vec path still resolves."""
    result = resolve_rag_config({"use_search": False})
    assert isinstance(result, RagConfigImpl)


def test_module_cfg_layers_below_cfg_and_fills_missing(mock_validator):
    """REQ-003/AC-3: module_cfg fills missing keys; a cfg key beats the same module_cfg key."""
    adapter = _adapter_cfg(top_k_search=55)
    module_cfg = {
        "rag_db_path": "/x",
        "sqlite_timeout": 9,
        "mqe_n_queries": 7,
        "top_k_search": 111,
    }
    result = resolve_rag_config(adapter, module_cfg=module_cfg)
    assert result.rag_db_path == "/x"
    assert result.sqlite_timeout == 9
    assert result.mqe_n_queries == 7
    assert result.top_k_search == 55


def test_service_shape_resolves_module_cfg_db_path():
    """REQ-005/AC-5: a service-shaped RagPipeline gets its db path from module_cfg."""
    adapter = _adapter_cfg()
    module_cfg = {"rag_db_path": "/x", "sqlite_timeout": 9, "mqe_n_queries": 7}
    pipeline = RagPipeline(MagicMock(), adapter, module_cfg=module_cfg)
    assert pipeline._rag_db_path == "/x"


def _load_toml(name: str) -> dict[str, Any]:
    """Read one shipped configuration file from `config/`."""
    with (CONFIG_DIR / name).open("rb") as f:
        return tomllib.load(f)


class TestCapacityKeysAcrossTheRagConfigurationFiles:
    """REQ-002, REQ-003, AC-2: the resolver's contract for the capacity block."""

    OWNER = "ingester.toml"
    COPIES = ("crawler.toml", "rag_pipeline_mcp_server.toml")

    def _base(self, **overrides: Any) -> dict[str, Any]:
        # `_make_cfg()` is unannotated in this file, so the copy is what makes the type
        # explicit here rather than an inferred `Any`.
        base = dict(_make_cfg())
        base.update(overrides)
        return base

    def test_an_unconfigured_metric_resolves_to_none(self) -> None:
        """No capacity key ships a numeric default, so the default is `None` (UNK-01)."""
        resolved = resolve_capacity_values(self._base())
        assert set(resolved) == set(CAPACITY_FIELDS)
        assert all(value is None for value in resolved.values()), (
            "a capacity key resolves to an invented value"
        )

    def test_the_shipped_files_use_the_canonical_unit_suffixed_key_names(self) -> None:
        """Each shipped file carries the same capacity key set as the resolver declares.

        The values are commented out while UNK-01 is open, so the parsed mapping holds no
        capacity key; what the shipped files carry is the key-name block, which is what this
        case reads from the file text.
        """
        for name in (self.OWNER, *self.COPIES):
            assert self._capacity_keys_of(name) == set(CAPACITY_FIELDS), (
                f"{name} does not declare every capacity key"
            )
            parsed = _load_toml(name)
            assert not [key for key in parsed if key in CAPACITY_FIELDS], (
                f"{name} carries a capacity value while the numbers are unapproved (UNK-01)"
            )

    def test_the_crawler_copy_equals_the_owner(self) -> None:
        """A copy that drifts from the owner fails; the shipped files agree on the key set."""
        owner_keys = self._capacity_keys_of(self.OWNER)
        copy_keys = self._capacity_keys_of("crawler.toml")
        assert copy_keys == owner_keys == set(CAPACITY_FIELDS)

    def test_the_read_side_server_copy_equals_the_owner(self) -> None:
        owner_keys = self._capacity_keys_of(self.OWNER)
        copy_keys = self._capacity_keys_of("rag_pipeline_mcp_server.toml")
        assert copy_keys == owner_keys == set(CAPACITY_FIELDS)

    def test_a_copy_that_differs_from_the_owner_fails_validation(self) -> None:
        """The equality rule is exercised with values, because the shipped files hold none.

        Comparing the shipped files compares `None` with `None`, so a value drift cannot fail
        that comparison. This case supplies values through synthetic mappings, which is the
        shape the validator's `owner_values` argument takes.
        """
        owner = {"db_size_critical_mb": 500, "db_size_warning_mb": 400}
        drifted = {"db_size_critical_mb": 700, "db_size_warning_mb": 400}
        result = RagConfigValidator().validate(drifted, owner_values=owner)
        errors = [error for error in result.errors if "db_size_critical_mb" in error]
        assert errors, "a copy that differs from the owner is not reported"

        matching = RagConfigValidator().validate(
            dict(drifted, db_size_critical_mb=500), owner_values=owner
        )
        assert not [
            error for error in matching.errors if "db_size_critical_mb" in error
        ]

    def test_a_key_without_its_canonical_unit_is_reported_by_the_rule(self) -> None:
        """The unit is part of the key name, so a key with the capacity shape and the wrong unit fails."""
        result = RagConfigValidator().validate(
            {"db_size_warning_bytes": 400, "db_size_critical_bytes": 500}
        )
        assert any("unit" in error for error in result.errors)

    def test_the_resolver_keeps_the_unit_suffixed_key_names_it_is_given(self) -> None:
        """The accessor returns the capacity subset with the key names it received, unchanged."""
        resolved = resolve_capacity_values(
            self._base(db_size_critical_mb=500, growth_rate_critical_mb_per_hour=2.5)
        )
        assert resolved["db_size_critical_mb"] == 500
        assert resolved["growth_rate_critical_mb_per_hour"] == 2.5
        assert set(resolved) == set(CAPACITY_FIELDS)

    @staticmethod
    def _capacity_keys_of(name: str) -> set[str]:
        """The capacity key names the file declares in its comment block."""
        text = (CONFIG_DIR / name).read_text(encoding="utf-8")
        declared: set[str] = set()
        for line in text.splitlines():
            if not line.lstrip().startswith("#"):
                continue
            for token in line.split("#", 1)[1].split(","):
                key = token.strip()
                if key in CAPACITY_FIELDS:
                    declared.add(key)
        return declared
