"""tests/test_rag_pipeline_mcp_service.py
Unit tests for RagPipelineMCPService (the single frozen configuration object, boundary checks).
"""

from __future__ import annotations

import dataclasses
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    RagDebugResponse,
    RagPipelineConfig,
    RagPipelineServiceError,
    RagRunRequest,
    RagRunResponse,
)
from mcp_servers.rag_pipeline.rag_pipeline_service import (
    RagPipelineMCPService,
    _hit_to_dict,
)
from rag.enums import PipelineOutcome
from rag.exceptions import RagPipelineError
from rag.models_data import TwoStageFetchResult
from rag.stage import AugmentRunResult
from shared.types import MergedHit, RankedHit, RawHit

# ── _hit_to_dict helper ───────────────────────────────────────────────────────


class TestHitToDict:
    def test_dataclass_raw_hit(self) -> None:
        hit = RawHit(chunk_id=1, content="text", url="http://u", title="T")
        result = _hit_to_dict(hit)
        assert isinstance(result, dict)
        assert result["chunk_id"] == 1
        assert result["content"] == "text"
        assert result["url"] == "http://u"

    def test_dataclass_merged_hit(self) -> None:
        hit = MergedHit(chunk_id=2, content="m", rrf_score=5.0)
        result = _hit_to_dict(hit)
        assert result["chunk_id"] == 2
        assert result["rrf_score"] == 5.0

    def test_dataclass_ranked_hit(self) -> None:
        hit = RankedHit(chunk_id=3, content="r", rerank_score=9.0)
        result = _hit_to_dict(hit)
        assert result["chunk_id"] == 3
        assert result["rerank_score"] == 9.0

    def test_dict_hit_raises_type_error(self) -> None:
        """The removed dict passthrough branch stays removed: a dict input raises."""
        with pytest.raises(TypeError, match="Unsupported hit type"):
            _hit_to_dict({"chunk_id": 4, "content": "d"})  # type: ignore[arg-type]  # — the unsupported payload is the negative test under test

    def test_unsupported_type_raises(self) -> None:
        class NotADataclass:
            pass

        with pytest.raises(TypeError, match="Unsupported hit type"):
            _hit_to_dict(NotADataclass())  # type: ignore[arg-type]  # — the unsupported payload is the negative test under test


# ── RagPipelineMCPService helpers ────────────────────────────────────────────


def _make_service_with_pipeline(pipeline_mock: Any) -> RagPipelineMCPService:
    svc = RagPipelineMCPService.__new__(RagPipelineMCPService)
    svc._http = MagicMock()
    svc._pipeline = pipeline_mock
    svc._doc_mgr = MagicMock()
    return svc


# ── run_pipeline ──────────────────────────────────────────────────────────────


class TestRunPipeline:
    @pytest.mark.asyncio
    async def test_query_with_hits_returns_augmented_response(self) -> None:
        hit = RawHit(
            chunk_id=1,
            content="hello",
            title="T",
            url="U",
        )
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(
            return_value=AugmentRunResult(
                text="[Source: T | U]\nhello",
                fetch_result=TwoStageFetchResult(
                    hits=[hit], min_score_applied=0.0, max_chunks_per_doc=0
                ),
            )
        )

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="test query")
        result = await svc.run_pipeline(req)

        assert isinstance(result, RagRunResponse)
        assert result.query == "test query"
        assert result.augmented_text == "[Source: T | U]\nhello"
        assert result.selected_hits == [dataclasses.asdict(hit)]
        pipeline.augment_run.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_empty_augmented_text(self) -> None:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(return_value=AugmentRunResult(text=""))

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="nothing matches")
        result = await svc.run_pipeline(req)

        assert result.augmented_text == ""
        assert result.selected_hits == []

    @pytest.mark.asyncio
    async def test_history_context_joined(self) -> None:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(return_value=AugmentRunResult(text="ctx"))

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="q", history_context=["utt1", "utt2"])
        await svc.run_pipeline(req)

        _call_kwargs = pipeline.augment_run.call_args.kwargs
        assert _call_kwargs["history_context"] == "utt1\nutt2"

    @pytest.mark.asyncio
    async def test_debug_fn_passed_when_debug_true(self) -> None:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(return_value=AugmentRunResult(text="ctx"))

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="q", debug=True)
        await svc.run_pipeline(req)

        _call_kwargs = pipeline.augment_run.call_args.kwargs
        assert _call_kwargs.get("debug_fn") is not None

    @pytest.mark.asyncio
    async def test_debug_fn_invoked_when_debug_true(self) -> None:
        """debug_fn closure body executes when augment calls it."""

        async def fake_augment_calls_debug(
            query: str, *, debug_fn: Any = None, history_context: str = ""
        ) -> AugmentRunResult:
            if debug_fn:
                debug_fn(
                    ["q1"],
                    [],
                    [MergedHit(chunk_id=1, content="")],
                    [RankedHit(chunk_id=2, content="")],
                )
            return AugmentRunResult(
                text="txt",
                fetch_result=TwoStageFetchResult(
                    hits=[RankedHit(chunk_id=2, content="")],
                    min_score_applied=0.0,
                    max_chunks_per_doc=0,
                ),
            )

        pipeline = MagicMock()
        pipeline.augment_run = fake_augment_calls_debug

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="q", debug=True)
        result = await svc.run_pipeline(req)
        assert result.augmented_text == "txt"

    @pytest.mark.asyncio
    async def test_debug_fn_none_when_debug_false(self) -> None:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(return_value=AugmentRunResult(text="ctx"))

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="q", debug=False)
        await svc.run_pipeline(req)

        _call_kwargs = pipeline.augment_run.call_args.kwargs
        assert _call_kwargs.get("debug_fn") is None

    @pytest.mark.asyncio
    async def test_dataclass_hits_serialized_correctly(self) -> None:
        """run_pipeline must serialize dataclass hits without TypeError."""
        hit_raw = RawHit(chunk_id=1, content="raw", url="http://r", title="R")
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(
            return_value=AugmentRunResult(
                text="augmented",
                fetch_result=TwoStageFetchResult(
                    hits=[hit_raw], min_score_applied=0.0, max_chunks_per_doc=0
                ),
            )
        )

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="q")
        result = await svc.run_pipeline(req)

        assert isinstance(result.selected_hits[0], dict)
        assert result.selected_hits[0]["chunk_id"] == 1
        assert result.selected_hits[0]["content"] == "raw"


# ── run_debug_pipeline ────────────────────────────────────────────────────────


class TestRunDebugPipeline:
    @pytest.mark.asyncio
    async def test_captures_intermediate_results(self) -> None:
        hit_merged = MergedHit(
            chunk_id=1,
            content="m",
            title="T",
            url="U",
            rrf_score=5.0,
        )
        hit_reranked = RankedHit(
            chunk_id=2,
            content="r",
            title="T",
            url="U",
            rerank_score=9.0,
        )

        async def fake_augment(
            query: str,
            *,
            debug_fn: Any = None,
            history_context: str = "",
        ) -> AugmentRunResult:
            if debug_fn is not None:
                debug_fn(["q1", "q2"], [], [hit_merged], [hit_reranked])
            return AugmentRunResult(
                text="result",
                fetch_result=TwoStageFetchResult(
                    hits=[hit_reranked], min_score_applied=0.0, max_chunks_per_doc=0
                ),
                timings={"MqeStage": 0.1, "SearchStage": 0.2},
            )

        pipeline = MagicMock()
        pipeline.augment_run = fake_augment

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="debug query")
        result = await svc.run_debug_pipeline(req)

        assert isinstance(result, RagDebugResponse)
        assert result.queries == ["q1", "q2"]
        assert result.merged_hits == [dataclasses.asdict(hit_merged)]
        assert result.reranked_hits == [dataclasses.asdict(hit_reranked)]
        assert result.elapsed == {"MqeStage": 0.1, "SearchStage": 0.2}
        assert result.augmented_text == "result"

    @pytest.mark.asyncio
    async def test_dataclass_hits_serialized_in_debug_response(self) -> None:
        """run_debug_pipeline must serialize dataclass hits without TypeError."""
        hit_merged = MergedHit(chunk_id=10, content="merged", rrf_score=5.5)
        hit_reranked = RankedHit(chunk_id=11, content="reranked", rerank_score=9.2)

        async def fake_augment(
            query: str,
            *,
            debug_fn: Any = None,
            history_context: str = "",
        ) -> AugmentRunResult:
            if debug_fn is not None:
                debug_fn(["q"], [], [hit_merged], [hit_reranked])
            return AugmentRunResult(
                text="result",
                fetch_result=TwoStageFetchResult(
                    hits=[hit_reranked], min_score_applied=0.0, max_chunks_per_doc=0
                ),
                timings={"MqeStage": 0.1},
            )

        pipeline = MagicMock()
        pipeline.augment_run = fake_augment

        svc = _make_service_with_pipeline(pipeline)
        req = RagRunRequest(query="debug query")
        result = await svc.run_debug_pipeline(req)

        assert isinstance(result.merged_hits[0], dict)
        assert result.merged_hits[0]["chunk_id"] == 10
        assert result.merged_hits[0]["rrf_score"] == 5.5
        assert isinstance(result.reranked_hits[0], dict)
        assert result.reranked_hits[0]["chunk_id"] == 11
        assert result.reranked_hits[0]["rerank_score"] == 9.2


# ── pipeline_or_raise ─────────────────────────────────────────────────────────


class TestPipelineOrRaise:
    @pytest.mark.asyncio
    async def test_raises_when_not_started(self) -> None:
        svc = RagPipelineMCPService()
        req = RagRunRequest(query="q")
        with pytest.raises(RuntimeError, match="not started"):
            await svc.run_pipeline(req)


# ── MCP tool formatters ───────────────────────────────────────────────────────


class TestFmtRunPipeline:
    def _pipeline(self, outcome: PipelineOutcome, text: str) -> MagicMock:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(
            return_value=AugmentRunResult(text=text, outcome=outcome)
        )
        return pipeline

    @pytest.mark.asyncio
    async def test_returns_augmented_text(self) -> None:
        pipeline = self._pipeline(PipelineOutcome.SUCCESS, "RAG context block")

        svc = _make_service_with_pipeline(pipeline)
        result = await svc.fmt_run_pipeline({"query": "q"})
        assert result == "RAG context block"

    @pytest.mark.asyncio
    async def test_degraded_outcome_returns_context(self) -> None:
        pipeline = self._pipeline(PipelineOutcome.DEGRADED, "RAG context block")

        svc = _make_service_with_pipeline(pipeline)
        result = await svc.fmt_run_pipeline({"query": "q"})
        assert result == "RAG context block"

    @pytest.mark.asyncio
    async def test_empty_outcome_returns_documented_text(self) -> None:
        pipeline = self._pipeline(PipelineOutcome.EMPTY, "")

        svc = _make_service_with_pipeline(pipeline)
        result = await svc.fmt_run_pipeline({"query": "q"})
        assert "No relevant documents" in result

    @pytest.mark.asyncio
    async def test_failure_outcome_raises_service_error(self) -> None:
        pipeline = self._pipeline(PipelineOutcome.FAILURE, "")

        svc = _make_service_with_pipeline(pipeline)
        with pytest.raises(RagPipelineServiceError, match="outcome=failure"):
            await svc.fmt_run_pipeline({"query": "q"})

    @pytest.mark.asyncio
    async def test_domain_exception_converted_with_cause(self) -> None:
        pipeline = self._pipeline(PipelineOutcome.FAILURE, "")
        pipeline.augment_run = AsyncMock(side_effect=RagPipelineError("DB open failed"))

        svc = _make_service_with_pipeline(pipeline)
        with pytest.raises(RagPipelineServiceError, match="DB open failed") as exc_info:
            await svc.fmt_run_pipeline({"query": "q"})
        assert isinstance(exc_info.value.__cause__, RagPipelineError)


class TestFmtDebugPipeline:
    @pytest.mark.asyncio
    async def test_returns_json_summary(self) -> None:
        async def fake_augment(
            query: str, *, debug_fn: Any = None, history_context: str = ""
        ) -> AugmentRunResult:
            if debug_fn:
                debug_fn(["q1"], [], [], [])
            return AugmentRunResult(text="augmented")

        pipeline = MagicMock()
        pipeline.augment_run = fake_augment

        svc = _make_service_with_pipeline(pipeline)
        result = await svc.fmt_debug_pipeline({"query": "q"})

        import orjson

        parsed = orjson.loads(result)
        assert parsed["query"] == "q"
        assert "queries" in parsed
        assert "elapsed" in parsed
        assert "augmented_text" in parsed


# ── start() lifecycle ─────────────────────────────────────────────────────────


class TestServiceStart:
    @pytest.mark.asyncio
    async def test_no_module_level_cfg_override(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """start() must not write to rag.pipeline._cfg."""

        import mcp_servers.rag_pipeline.rag_pipeline_models as models_module
        import rag.pipeline as agent_rag

        fake_cfg = models_module.RagPipelineConfig(
            use_mqe=True,
            use_rrf=True,
            use_rerank=True,
            top_k_search=5,
            top_k_rerank=10,
            llm_url="http://llm.local",
            embed_url="http://embed.local",
            rag_db_path=":memory:",
            sqlite_vec_so="/test/vec0.so",
        )
        monkeypatch.setattr(models_module.RagPipelineConfig, "load", lambda: fake_cfg)

        svc = RagPipelineMCPService()
        await svc.start()
        assert not hasattr(agent_rag, "_cfg"), (
            "rag.pipeline._cfg must not be set by RagPipelineMCPService.start()"
        )

    @pytest.mark.asyncio
    async def test_start_creates_pipeline_and_http_client(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """start() builds httpx.AsyncClient and RagPipeline from config."""

        import mcp_servers.rag_pipeline.rag_pipeline_models as models_module

        fake_cfg = models_module.RagPipelineConfig(
            use_mqe=True,
            use_rrf=True,
            use_rerank=True,
            top_k_search=5,
            top_k_rerank=10,
            llm_url="http://llm.local",
            embed_url="http://embed.local",
            rag_db_path=":memory:",
            sqlite_vec_so="/test/vec0.so",
        )
        monkeypatch.setattr(models_module.RagPipelineConfig, "load", lambda: fake_cfg)

        svc = RagPipelineMCPService()
        await svc.start()
        assert svc._pipeline is not None
        assert svc._http is not None
        await svc.stop()

    @pytest.mark.asyncio
    async def test_start_hands_the_same_dto_to_the_pipeline(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """One frozen DTO instance reaches RagPipeline; no module dict is layered."""

        import rag.pipeline as pipeline_module

        seen: dict[str, Any] = {}

        class _Spy:
            def __init__(self, http: Any, cfg: Any, **kwargs: Any) -> None:
                seen["cfg"] = cfg
                seen["kwargs"] = kwargs

        monkeypatch.setattr(pipeline_module, "RagPipeline", _Spy)
        cfg = RagPipelineConfig(
            llm_url="http://llm.local",
            embed_url="http://embed.local",
            rag_db_path=":memory:",
        )

        svc = RagPipelineMCPService()
        await svc.start(cfg)

        assert seen["cfg"] is cfg
        assert seen["kwargs"] == {}
        await svc.stop()

    @pytest.mark.asyncio
    async def test_stop_closes_http_client(self) -> None:
        """stop() closes the http client when it was set."""
        svc = RagPipelineMCPService.__new__(RagPipelineMCPService)
        mock_http = AsyncMock()
        svc._http = mock_http
        svc._pipeline = None
        await svc.stop()
        mock_http.aclose.assert_awaited_once()


# ── Document management ───────────────────────────────────────────────────────


class TestFmtListDocuments:
    async def test_returns_rows(self, monkeypatch: Any) -> None:
        service = RagPipelineMCPService()
        monkeypatch.setattr(
            service._doc_mgr,
            "list_documents",
            lambda lang=None, limit=20: [
                {"url": "file:///a.md", "lang": "en", "chunk_count": 3}
            ],
        )
        result = await service.fmt_list_documents({"limit": 5})
        assert "file:///a.md" in result
        assert "3 chunks" in result

    async def test_returns_no_documents_when_empty(self, monkeypatch: Any) -> None:
        service = RagPipelineMCPService()
        monkeypatch.setattr(
            service._doc_mgr, "list_documents", lambda lang=None, limit=20: []
        )
        result = await service.fmt_list_documents({})
        assert "No documents" in result

    async def test_passes_lang_filter(self, monkeypatch: Any) -> None:
        called_with: dict[str, Any] = {}

        def _list(lang: str | None = None, limit: int = 20) -> list[dict]:
            called_with["lang"] = lang
            called_with["limit"] = limit
            return []

        service = RagPipelineMCPService()
        monkeypatch.setattr(service._doc_mgr, "list_documents", _list)
        await service.fmt_list_documents({"lang": "ja", "limit": 10})
        assert called_with["lang"] == "ja"
        assert called_with["limit"] == 10


class TestFmtDeleteDocument:
    async def test_found_returns_deleted(self, monkeypatch: Any) -> None:
        pipeline = MagicMock()
        service = _make_service_with_pipeline(pipeline)
        monkeypatch.setattr(service._doc_mgr, "delete_document", lambda url: True)
        result = await service.fmt_delete_document({"url": "file:///a.md"})
        assert "Deleted" in result

    async def test_not_found_returns_not_found(self, monkeypatch: Any) -> None:
        pipeline = MagicMock()
        service = _make_service_with_pipeline(pipeline)
        monkeypatch.setattr(service._doc_mgr, "delete_document", lambda url: False)
        result = await service.fmt_delete_document({"url": "file:///a.md"})
        assert "Not found" in result

    async def test_missing_url_returns_error(self) -> None:
        service = RagPipelineMCPService()
        result = await service.fmt_delete_document({})
        assert "Error" in result or "required" in result.lower()

    async def test_whitespace_only_url_returns_required_error(self) -> None:
        """A url that is a string but blank after stripping must still error,
        without ever reaching DocumentManager.delete_document()."""
        service = RagPipelineMCPService()
        result = await service.fmt_delete_document({"url": "   "})
        assert result == "Error: url is required."


class TestServiceBoundaryArguments:
    """Blank and out-of-range arguments are rejected before the pipeline or manager."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("query", ["", "   ", "\n\t", None, 3])
    async def test_blank_query_is_rejected(self, query: Any) -> None:
        svc = _make_service_with_pipeline(MagicMock())
        assert (
            await svc.fmt_run_pipeline({"query": query}) == "Error: query is required."
        )
        assert (
            await svc.fmt_debug_pipeline({"query": query})
            == "Error: query is required."
        )

    @pytest.mark.asyncio
    @pytest.mark.parametrize("url", ["", "   "])
    async def test_blank_url_is_rejected(self, url: str) -> None:
        svc = RagPipelineMCPService()
        assert await svc.fmt_delete_document({"url": url}) == "Error: url is required."

    @pytest.mark.asyncio
    async def test_invalid_lang_is_rejected(self) -> None:
        svc = RagPipelineMCPService()
        result = await svc.fmt_list_documents({"lang": "fr"})
        assert result == "Error: lang must be 'ja' or 'en'."

    @pytest.mark.asyncio
    @pytest.mark.parametrize("limit", [0, 201, -1, "5", 2.5, True])
    async def test_invalid_limit_is_rejected(self, limit: Any) -> None:
        svc = RagPipelineMCPService()
        result = await svc.fmt_list_documents({"limit": limit})
        assert result.startswith("Error: limit must be an integer between 1 and 200")

    @pytest.mark.asyncio
    @pytest.mark.parametrize("formatter", ["fmt_run_pipeline", "fmt_debug_pipeline"])
    async def test_oversized_history_context_is_rejected(self, formatter: str) -> None:
        """The published history bounds are enforced: dispatch turns the error into
        `Validation error: ...` (new text only for inputs the schema already refused)."""
        svc = _make_service_with_pipeline(MagicMock())
        too_many = {"query": "q", "history_context": ["a"] * 11}
        too_long = {"query": "q", "history_context": ["x" * 1001]}
        for args in (too_many, too_long):
            with pytest.raises(ValueError, match="history_context"):
                await getattr(svc, formatter)(args)

    @pytest.mark.asyncio
    async def test_history_context_at_the_bounds_is_accepted(self) -> None:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(
            return_value=AugmentRunResult(text="ctx", outcome=PipelineOutcome.SUCCESS)
        )
        svc = _make_service_with_pipeline(pipeline)
        args = {"query": "q", "history_context": ["x" * 1000] * 10}
        assert await svc.fmt_run_pipeline(args) == "ctx"

    @pytest.mark.asyncio
    async def test_query_reaches_the_pipeline_unchanged(self) -> None:
        pipeline = MagicMock()
        pipeline.augment_run = AsyncMock(
            return_value=AugmentRunResult(text="ctx", outcome=PipelineOutcome.SUCCESS)
        )
        svc = _make_service_with_pipeline(pipeline)
        await svc.fmt_run_pipeline({"query": "  padded  "})
        assert pipeline.augment_run.await_args.args[0] == "  padded  "

    @pytest.mark.asyncio
    async def test_delete_uses_the_stripped_url(self) -> None:
        svc = _make_service_with_pipeline(MagicMock())
        delete = MagicMock(return_value=True)
        svc._doc_mgr = MagicMock(delete_document=delete)
        assert (
            await svc.fmt_delete_document({"url": "  file:///a.md  "})
            == "Deleted: file:///a.md"
        )
        delete.assert_called_once_with("file:///a.md")

    @pytest.mark.asyncio
    async def test_list_documents_passes_the_validated_values(self) -> None:
        svc = _make_service_with_pipeline(MagicMock())
        listing = MagicMock(return_value=[])
        svc._doc_mgr = MagicMock(list_documents=listing)
        await svc.fmt_list_documents({})
        listing.assert_called_once_with(None, 20)

    @pytest.mark.asyncio
    async def test_an_explicit_null_lang_means_no_filter(self) -> None:
        svc = _make_service_with_pipeline(MagicMock())
        listing = MagicMock(return_value=[])
        svc._doc_mgr = MagicMock(list_documents=listing)
        await svc.fmt_list_documents({"lang": None, "limit": 5})
        listing.assert_called_once_with(None, 5)

    @pytest.mark.asyncio
    async def test_debug_tool_ignores_a_debug_argument(self) -> None:
        pipeline = MagicMock()

        async def fake_augment(*args: Any, **kwargs: Any) -> AugmentRunResult:
            kwargs["debug_fn"](["q"], [], [], [])
            return AugmentRunResult(text="augmented")

        pipeline.augment_run = fake_augment
        svc = _make_service_with_pipeline(pipeline)

        result = await svc.fmt_debug_pipeline({"query": "q", "debug": False})

        assert "augmented" in result
