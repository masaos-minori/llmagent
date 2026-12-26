"""tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py

Characterization tests for RagPipelineConfig.from_dict / .load(), the two
code paths in rag_pipeline_models.py not exercised by
test_rag_pipeline_mcp_service.py (which only constructs RagPipelineConfig
directly via its dataclass __init__, never through from_dict/load).
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import pytest
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    LIMIT_MAX,
    LIMIT_MIN,
    RagDebugRequest,
    RagDeleteDocumentRequest,
    RagListDocumentsRequest,
    RagPipelineConfig,
    RagRunRequest,
)
from pydantic import ValidationError
from shared.config_loader import ConfigLoader


class TestRagPipelineConfigFromDict:
    def test_defaults_when_dict_empty(self) -> None:
        cfg = RagPipelineConfig.from_dict({})
        assert cfg == RagPipelineConfig()

    def test_defaults_match_operational_toml(self) -> None:
        # Source of truth: config/rag_pipeline_mcp_server.toml's operational values.
        # A future edit to either side without the other must fail this test.
        cfg = RagPipelineConfig()
        assert cfg.top_k_search == 20
        assert cfg.top_k_rerank == 15
        assert cfg.rag_min_score == 2.0
        assert cfg.refiner_max_chars_per_chunk == 300

    def test_custom_values_are_mapped(self) -> None:
        raw: dict[str, Any] = {
            "llm_url": "http://llm.example",
            "embed_url": "http://embed.example",
            "rag_db_path": "/tmp/rag.sqlite",
            "sqlite_vec_so": "/tmp/vec0.so",
            "sqlite_timeout": 15,
            "sqlite_busy_timeout_ms": 5000,
            "mqe_n_queries": 7,
            "mqe_prompt_template": "mqe {query}",
            "rerank_prompt_template": "rerank {query}",
            "use_mqe": False,
            "use_rrf": False,
            "rrf_k": 30,
            "use_rerank": False,
            "use_refiner": True,
            "top_k_search": 8,
            "top_k_rerank": 16,
            "rag_top_k": 4,
            "rag_min_score": 0.5,
            "max_chunks_per_doc": 2,
            "refiner_max_tokens": 128,
            "refiner_max_chars_per_chunk": 400,
            "refiner_timeout": 12.5,
        }
        cfg = RagPipelineConfig.from_dict(raw)
        assert cfg.llm_url == "http://llm.example"
        assert cfg.embed_url == "http://embed.example"
        assert cfg.rag_db_path == "/tmp/rag.sqlite"
        assert cfg.sqlite_vec_so == "/tmp/vec0.so"
        assert cfg.sqlite_timeout == 15
        assert cfg.sqlite_busy_timeout_ms == 5000
        assert cfg.mqe_n_queries == 7
        assert cfg.mqe_prompt_template == "mqe {query}"
        assert cfg.rerank_prompt_template == "rerank {query}"
        assert cfg.use_mqe is False
        assert cfg.use_rrf is False
        assert cfg.rrf_k == 30
        assert cfg.use_rerank is False
        assert cfg.use_refiner is True
        assert cfg.top_k_search == 8
        assert cfg.top_k_rerank == 16
        assert cfg.rag_top_k == 4
        assert cfg.rag_min_score == 0.5
        assert cfg.max_chunks_per_doc == 2
        assert cfg.refiner_max_tokens == 128
        assert cfg.refiner_max_chars_per_chunk == 400
        assert cfg.refiner_timeout == 12.5

    def test_auth_token_is_read(self) -> None:
        """auth_token is the inbound token read from the config."""
        cfg = RagPipelineConfig.from_dict({"auth_token": "inbound"})
        assert cfg.auth_token == "inbound"

    def test_auth_token_defaults_to_empty(self) -> None:
        assert RagPipelineConfig.from_dict({}).auth_token == ""

    def test_numeric_string_values_are_rejected(self) -> None:
        """from_dict uses get_typed-style validation: stringly-typed numbers
        are rejected with ValueError rather than silently coerced."""
        with pytest.raises(ValueError):
            RagPipelineConfig.from_dict(
                {
                    "sqlite_timeout": "45",
                    "rrf_k": "90",
                    "rag_min_score": "1.5",
                    "refiner_timeout": "20.0",
                }
            )

    def test_falsy_present_values_are_not_treated_as_missing(self) -> None:
        """d.get(key, default) only falls back on a missing key, not a falsy
        one -- explicit 0/""/False values must survive, not silently revert
        to the dataclass default."""
        cfg = RagPipelineConfig.from_dict(
            {
                "use_mqe": False,
                "rag_min_score": 0.0,
            }
        )
        # sqlite_timeout's minimum is enforced on load(); see
        # test_sqlite_timeout_range_is_enforced_on_load.
        assert cfg.use_mqe is False
        assert cfg.rag_min_score == 0.0

    def test_unknown_keys_are_ignored(self) -> None:
        cfg = RagPipelineConfig.from_dict({"not_a_real_field": "x", "llm_url": "u"})
        assert cfg.llm_url == "u"
        assert not hasattr(cfg, "not_a_real_field")


class TestRagPipelineConfigTypeValidation:
    def test_missing_keys_return_defaults(self) -> None:
        cfg = RagPipelineConfig.from_dict({})
        assert cfg.sqlite_timeout == 30
        assert cfg.rrf_k == 60
        assert cfg.rag_min_score == 2.0
        assert cfg.refiner_timeout == 30.0

    @pytest.mark.parametrize(
        ("key", "expected"),
        [
            ("llm_url", ""),
            ("embed_url", ""),
            ("rag_db_path", ""),
            ("sqlite_vec_so", ""),
            ("sqlite_timeout", 30),
            ("sqlite_busy_timeout_ms", 30000),
            ("mqe_n_queries", 3),
            ("mqe_prompt_template", ""),
            ("rerank_prompt_template", ""),
            ("use_mqe", True),
            ("use_rrf", True),
            ("rrf_k", 60),
            ("use_rerank", True),
            ("use_refiner", False),
            ("top_k_search", 20),
            ("top_k_rerank", 15),
            ("rag_top_k", 5),
            ("rag_min_score", 2.0),
            ("max_chunks_per_doc", 3),
            ("refiner_max_tokens", 512),
            ("refiner_max_chars_per_chunk", 300),
            ("refiner_timeout", 30.0),
            ("auth_token", ""),
        ],
    )
    def test_an_absent_key_resolves_to_its_recorded_default(
        self, key: str, expected: object
    ) -> None:
        """Literal values recorded before the defaults were single-sourced, so a
        later edit of a field default fails here instead of drifting silently."""
        value = getattr(RagPipelineConfig.from_dict({}), key)
        assert value == expected
        assert type(value) is type(expected)

    @pytest.mark.parametrize(
        ("key", "expected"),
        [("sqlite_timeout", 30), ("llm_url", ""), ("auth_token", "")],
    )
    def test_a_present_none_keeps_its_per_idiom_result(
        self, key: str, expected: object
    ) -> None:
        """get_typed and get_str treat None as absent."""
        assert getattr(RagPipelineConfig.from_dict({key: None}), key) == expected

    @pytest.mark.parametrize(
        "key",
        [
            "llm_url",
            "embed_url",
            "rag_db_path",
            "sqlite_vec_so",
            "mqe_prompt_template",
            "rerank_prompt_template",
        ],
    )
    def test_wrong_type_string_field_raises(self, key: str) -> None:
        with pytest.raises(ValueError, match=f"'{key}' must be a string, got list"):
            RagPipelineConfig.from_dict({key: ["x"]})

    def test_wrong_type_int_field_raises(self) -> None:
        with pytest.raises(ValueError):
            RagPipelineConfig.from_dict({"sqlite_timeout": "not-an-int"})

    def test_wrong_type_float_field_raises(self) -> None:
        with pytest.raises(ValueError):
            RagPipelineConfig.from_dict({"refiner_timeout": "slow"})

    def test_int_for_float_field_is_widened(self) -> None:
        cfg = RagPipelineConfig.from_dict({"rag_min_score": 0})

        assert type(cfg.rag_min_score) is float
        assert cfg.rag_min_score == 0.0


class TestRagPipelineConfigLoad:
    def test_load_delegates_to_config_loader_with_expected_filename(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        captured: dict[str, Any] = {}

        def fake_load(self: ConfigLoader, *names: str) -> dict[str, Any]:
            captured["names"] = names
            return {"llm_url": "http://from-toml", "top_k_search": 9}

        monkeypatch.setattr(ConfigLoader, "load", fake_load)

        cfg = RagPipelineConfig.load()

        assert captured["names"] == ("rag_pipeline_mcp_server.toml",)
        assert cfg.llm_url == "http://from-toml"
        assert cfg.top_k_search == 9
        # Fields absent from the fake TOML payload fall back to dataclass defaults.
        assert cfg.use_mqe is True

    def test_load_propagates_config_loader_errors(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """load() is documented as fail-fast: it must not swallow errors
        raised by ConfigLoader (e.g. missing/malformed TOML file)."""

        def raising_load(self: ConfigLoader, *names: str) -> dict[str, Any]:
            raise ValueError("boom")

        monkeypatch.setattr(ConfigLoader, "load", raising_load)

        with pytest.raises(ValueError, match="boom"):
            RagPipelineConfig.load()

    def test_load_rejects_removed_rag_auth_token(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-003: the outbound token key was removed; the loader fails fast on it."""

        def fake_load(self: ConfigLoader, *names: str) -> dict[str, Any]:
            return {"llm_url": "http://from-toml", "rag_auth_token": "outbound"}

        monkeypatch.setattr(ConfigLoader, "load", fake_load)

        with pytest.raises(ValueError, match="rag_auth_token"):
            RagPipelineConfig.load()

    def test_sqlite_timeout_range_is_enforced_on_load(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """REQ-012/AC-3: load() is the fail-fast gate; 1 and 30 stay accepted."""

        def fake_load(self: ConfigLoader, *names: str) -> dict[str, Any]:
            return {"llm_url": "http://from-toml", "sqlite_timeout": 0}

        monkeypatch.setattr(ConfigLoader, "load", fake_load)

        with pytest.raises(ValueError, match="sqlite_timeout"):
            RagPipelineConfig.load()

        assert RagPipelineConfig.from_dict({"sqlite_timeout": 1}).sqlite_timeout == 1
        assert RagPipelineConfig.from_dict({"sqlite_timeout": 30}).sqlite_timeout == 30


class TestRagPipelineConfigSingleObject:
    """`RagPipelineConfig` is the one immutable runtime configuration object."""

    def test_the_dto_is_immutable(self) -> None:
        import dataclasses

        cfg = RagPipelineConfig()
        with pytest.raises(dataclasses.FrozenInstanceError):
            cfg.top_k_search = 1  # type: ignore[misc]  # — the assignment is the frozen-dataclass behavior under test

    @pytest.mark.parametrize("key", ["use_mqe", "use_rrf", "use_rerank", "use_refiner"])
    @pytest.mark.parametrize("bad", ["false", "true", 1, 0, None])
    def test_a_non_boolean_switch_is_rejected_with_the_key(
        self, key: str, bad: object
    ) -> None:
        with pytest.raises(ValueError, match=key):
            RagPipelineConfig.from_dict({key: bad})

    def test_every_supported_key_maps_to_exactly_one_field(self) -> None:
        import dataclasses

        raw: dict[str, Any] = {
            "llm_url": "http://llm.example",
            "embed_url": "http://embed.example",
            "rag_db_path": "/tmp/rag.sqlite",
            "sqlite_vec_so": "/tmp/vec0.so",
            "sqlite_timeout": 15,
            "sqlite_busy_timeout_ms": 5000,
            "mqe_n_queries": 7,
            "mqe_prompt_template": "m {query}",
            "rerank_prompt_template": "r {query}",
            "use_mqe": False,
            "use_rrf": False,
            "rrf_k": 11,
            "use_rerank": False,
            "use_refiner": True,
            "top_k_search": 31,
            "top_k_rerank": 21,
            "rag_top_k": 6,
            "rag_min_score": 1.5,
            "max_chunks_per_doc": 4,
            "refiner_max_tokens": 100,
            "refiner_max_chars_per_chunk": 200,
            "refiner_timeout": 9.0,
            "auth_token": "tok",
        }
        cfg = RagPipelineConfig.from_dict(raw)
        values = dataclasses.asdict(cfg)
        for key, expected in raw.items():
            assert values[key] == expected

    def test_the_dto_satisfies_the_rag_config_protocol_and_search_is_on(self) -> None:
        from shared.types import RagConfig

        cfg = RagPipelineConfig()
        for name in RagConfig.__annotations__:
            assert hasattr(cfg, name), name
        assert cfg.use_search is True

    def test_the_dto_carries_no_embedding_keys(self) -> None:
        """REQ-007/AC-5: embed_retry and embed_workers are ingestion-dict keys;
        the query-side MCP DTO carries neither."""
        cfg = RagPipelineConfig()
        assert not hasattr(cfg, "embed_retry")
        assert not hasattr(cfg, "embed_workers")

    def test_the_view_reads_the_same_instance_values(self) -> None:
        cfg = RagPipelineConfig.from_dict({"top_k_search": 33, "use_mqe": False})
        view = cfg.non_secret_view()
        assert view["top_k_search"] == 33
        assert view["use_mqe"] is False


class TestRequestModels:
    """The request models are the single source of the schema and of argument validation."""

    @pytest.mark.parametrize("model", [RagRunRequest, RagDebugRequest])
    @pytest.mark.parametrize("query", ["", "   ", "\n\t", None, 3])
    def test_blank_or_non_string_query_is_rejected(
        self, model: type[RagRunRequest] | type[RagDebugRequest], query: Any
    ) -> None:
        with pytest.raises(ValidationError):
            model(query=query)

    @pytest.mark.parametrize("model", [RagRunRequest, RagDebugRequest])
    def test_query_is_kept_exactly_as_sent(
        self, model: type[RagRunRequest] | type[RagDebugRequest]
    ) -> None:
        assert model(query="  hello  ").query == "  hello  "

    @pytest.mark.parametrize("model", [RagRunRequest, RagDebugRequest])
    def test_history_context_bounds(
        self, model: type[RagRunRequest] | type[RagDebugRequest]
    ) -> None:
        assert model(query="q", history_context=["a"] * 10)
        assert model(query="q", history_context=["x" * 1000])
        with pytest.raises(ValidationError):
            model(query="q", history_context=["a"] * 11)
        with pytest.raises(ValidationError):
            model(query="q", history_context=["x" * 1001])

    def test_defaults(self) -> None:
        run = RagRunRequest(query="q")
        assert run.history_context == []
        assert run.debug is False
        listing = RagListDocumentsRequest()
        assert listing.lang is None
        assert listing.limit == 20

    @pytest.mark.parametrize("limit", [LIMIT_MIN, 20, LIMIT_MAX])
    def test_limit_accepts_the_bounds(self, limit: int) -> None:
        assert RagListDocumentsRequest(limit=limit).limit == limit

    @pytest.mark.parametrize("limit", [0, LIMIT_MAX + 1, -1, "5", 2.5, True, None])
    def test_limit_rejects_out_of_range_and_non_integers(self, limit: Any) -> None:
        with pytest.raises(ValidationError):
            RagListDocumentsRequest(limit=limit)

    @pytest.mark.parametrize("lang", ["ja", "en", None])
    def test_lang_accepts_the_two_languages_and_none(self, lang: Any) -> None:
        assert RagListDocumentsRequest(lang=lang).lang == lang

    @pytest.mark.parametrize("lang", ["fr", 3, ""])
    def test_lang_rejects_anything_else(self, lang: Any) -> None:
        with pytest.raises(ValidationError):
            RagListDocumentsRequest(lang=lang)

    def test_url_is_stripped_and_blank_is_rejected(self) -> None:
        assert RagDeleteDocumentRequest(url="  file:///a.md  ").url == "file:///a.md"
        for url in ("", "   ", None, 3):
            with pytest.raises(ValidationError):
                RagDeleteDocumentRequest(url=url)  # type: ignore[arg-type]  # — test-only: invalid url values (None, int) are passed on purpose

    def test_undeclared_arguments_are_ignored(self) -> None:
        """The models are not strict: an extra argument stays accepted, as before."""
        extra: dict[str, Any] = {"extra": "x"}
        assert RagDeleteDocumentRequest(url="u", **extra).url == "u"


def test_the_shipped_config_loads_its_strings_unchanged() -> None:
    path = Path(__file__).parents[3] / "config" / "rag_pipeline_mcp_server.toml"
    raw = tomllib.loads(path.read_text())
    cfg = RagPipelineConfig.from_dict({**raw, "auth_token": "t"})
    for key in (
        "llm_url",
        "embed_url",
        "rag_db_path",
        "sqlite_vec_so",
        "mqe_prompt_template",
        "rerank_prompt_template",
    ):
        assert getattr(cfg, key) == raw[key]
